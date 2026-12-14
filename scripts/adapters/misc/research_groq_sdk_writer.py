"""One deliberate Groq SDK recovery attempt; dry-run unless --send is present.

No article is authored locally. Input bytes, logical parameters and this source
are frozen before sending. A directory with an attempt or interrupted lock is
never replayed. The 900 second timeout is an HTTPX per-operation/socket timeout,
not a guaranteed wall-clock deadline. No retries, redirects or continuation.

Only assistant message.content is retained. Raw responses, reasoning, headers,
exception messages and credential values are never persisted. A provider model
label is not proof of model weights; semantic/editorial acceptance is not tested.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_ROOT = _Path(__file__).resolve().parent
while _ROOT.name != "scripts" and _ROOT.parent != _ROOT:
    _ROOT = _ROOT.parent
_SKILL_ROOT = _ROOT.parent
for _p in [_ROOT] + [q for q in _ROOT.rglob("*") if q.is_dir()]:
    _s = str(_p)
    if _s not in _sys.path:
        _sys.path.insert(0, _s)
import _paths


import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import importlib.util
import json
import logging
import math
import os
from pathlib import Path
import re
import ssl
import sys
from typing import Mapping
from urllib.parse import urlsplit
from urllib.request import getproxies, proxy_bypass
import uuid

MODEL = "openai/gpt-oss-120b"
ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
BASE_URL = "https://api.groq.com"
KEY_ENV = "GROQ_API_KEY"
TIMEOUT_SECONDS = 900.0
SDK_VERSION = "1.7.0"
HTTPX_VERSION = "0.28.1"
CONFIGURED_READER = Path(__file__).resolve().with_name("research_external_writer_configured.py")
CONTENT_FILE = "message.content.raw.txt"
SAFE_ERRORS = frozenset({"permissions_error", "model_permission_blocked_org",
    "model_permission_blocked_project", "invalid_api_key", "invalid_request_error",
    "rate_limit_exceeded", "access_denied", "request_too_large", "context_length_exceeded",
    "tokens", "rate_limit_error", "authentication_error", "permission_error"})
FINISH_REASONS = frozenset({"stop", "length", "content_filter", "tool_calls", "function_call"})


class WriterError(ValueError):
    """Static error codes only."""


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise WriterError("invalid_cli_arguments")


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode("utf-8")


def write_new(path: Path, raw: bytes) -> None:
    with path.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def quiet_logging():
    # Keep SDK debug logging from retaining prompts, responses or credentials.
    previous = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        yield
    finally:
        logging.disable(previous)


def configured_environment(*, environ=None, platform_name=None, registry_module=None):
    """Execute the sibling selected-variable fallback, never enumerate."""
    dependency_name = "research_external_writer"
    previous = sys.modules.get(dependency_name)
    sibling = CONFIGURED_READER.with_name("research_external_writer.py")
    dependency_spec = importlib.util.spec_from_file_location(dependency_name, sibling)
    dependency = importlib.util.module_from_spec(dependency_spec)
    sys.modules[dependency_name] = dependency
    try:
        dependency_spec.loader.exec_module(dependency)
        spec = importlib.util.spec_from_file_location("_groq_selected_configured_reader", CONFIGURED_READER)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.configured_environment("groq", read_credentials=True,
            environ=environ, platform_name=platform_name, registry_module=registry_module)
    except Exception:
        raise WriterError("selected_credential_configuration_unavailable") from None
    finally:
        if previous is None:
            sys.modules.pop(dependency_name, None)
        else:
            sys.modules[dependency_name] = previous


def load_key(**dependencies) -> str:
    selected = configured_environment(**dependencies)
    key = selected.get(KEY_ENV)
    if not isinstance(key, str) or not key:
        raise WriterError("missing_selected_key_no_request")
    if (key != key.strip() or not key.isascii()
            or any(ord(character) < 33 or ord(character) > 126 for character in key)):
        raise WriterError("invalid_selected_key_no_request")
    return key


def safe_error(error, result: dict) -> None:
    """Inspect errors in memory; persist only fixed categories and known labels."""
    status = getattr(error, "status_code", None)
    if type(status) is int and 100 <= status <= 599:
        result["http_status"] = status
        result["status"] = "http_error"
    else:
        name = type(error).__name__
        result["status"] = ("timeout_outcome_unknown" if name in
            {"APITimeoutError", "TimeoutException", "ReadTimeout", "ConnectTimeout"}
            else "request_failed_outcome_unknown")
    body = getattr(error, "body", None)
    if isinstance(body, dict):
        public = body.get("error", body)
        if isinstance(public, dict):
            for source, destination in (("code", "public_error_code"), ("type", "public_error_type")):
                value = public.get(source)
                if isinstance(value, str) and value in SAFE_ERRORS:
                    result[destination] = value
            # These are fixed booleans, never text excerpts from the error body.
            message = public.get("message")
            if isinstance(message, str):
                lowered = message.lower()
                if "request too large" in lowered or "context length" in lowered:
                    result["request_too_large_marker"] = True
                if "rate limit" in lowered:
                    result["rate_limit_marker"] = True


def public_result(parsed, key: str, result: dict) -> bytes | None:
    choices = getattr(parsed, "choices", None)
    if not isinstance(choices, list) or len(choices) != 1:
        raise WriterError("invalid_public_response_shape")
    choice = choices[0]
    message = getattr(choice, "message", None)
    if getattr(message, "role", None) != "assistant":
        raise WriterError("invalid_public_response_role")
    content = getattr(message, "content", None)
    if content is not None and not isinstance(content, str):
        raise WriterError("invalid_public_content_type")
    # Check before retaining any bytes or provider-controlled labels.
    label = getattr(parsed, "model", None)
    if (isinstance(content, str) and key in content) or (isinstance(label, str) and key in label):
        raise WriterError("secret_echo_blocked_public_not_retained")
    if isinstance(label, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/:+\-]{0,127}", label):
        result["returned_model"] = label
    finish = getattr(choice, "finish_reason", None)
    result["finish_reason"] = finish if finish in FINISH_REASONS else "unknown_not_retained"
    result["termination_complete"] = finish == "stop"
    result["public_text_valid"] = isinstance(content, str) and bool(content.strip())
    result["tool_or_function_call_present"] = bool(getattr(message, "tool_calls", None)
                                                  or getattr(message, "function_call", None))
    result["refusal_present"] = bool(getattr(message, "refusal", None))
    result["complete_response"] = (result["termination_complete"] and result["public_text_valid"]
        and not result["tool_or_function_call_present"] and not result["refusal_present"])
    result["status"] = ("complete_response" if result["complete_response"] else
        "incomplete_length" if finish == "length" else "incomplete_public_response")
    usage = getattr(parsed, "usage", None)
    numbers = {}
    for name in ("prompt_tokens", "completion_tokens", "total_tokens",
                 "prompt_time", "completion_time", "queue_time", "total_time"):
        value = getattr(usage, name, None)
        if (type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 2**63 - 1):
            numbers[name] = value
    result["usage"] = numbers
    return content.encode("utf-8") if isinstance(content, str) else None


def run(prompt, output_dir, *, model: str, max_output_tokens: int,
        prompt_sha256: str, send: bool = False, environ: Mapping[str, str] | None = None,
        platform_name=None, registry_module=None, _transport=None, _client_factory=None,
        _getproxies=None, _proxy_bypass=None) -> dict:
    """Injection is for offline tests and can never establish live provenance."""
    if model != MODEL:
        raise WriterError("exact_model_required")
    if type(max_output_tokens) is not int or not 1 <= max_output_tokens <= 65536:
        raise WriterError("explicit_valid_completion_budget_required")
    if not isinstance(prompt_sha256, str) or not re.fullmatch("[0-9a-f]{64}", prompt_sha256):
        raise WriterError("explicit_prompt_sha256_required")
    prompt_path, directory = Path(prompt).resolve(), Path(output_dir).resolve()
    original = prompt_path.read_bytes()
    if sha256(original) != prompt_sha256:
        raise WriterError("frozen_prompt_hash_mismatch")
    text = original.decode("utf-8", errors="strict")
    if not text:
        raise WriterError("empty_prompt")
    # On send, detect a credential accidentally embedded in the input before
    # creating any artifact. Dry-run deliberately never reads a credential.
    key = None
    if send:
        key = load_key(environ=environ, platform_name=platform_name, registry_module=registry_module)
        if key in text:
            raise WriterError("secret_echo_in_prompt_no_request")
    plan = {
        "schema": "groq-sdk-recovery-plan-v1", "logical_trial": "separate_official_sdk_transport_recovery",
        "source_kind": "official-sdk-call", "adapter_sha256": sha256(Path(__file__).read_bytes()),
        "prompt": {"path": str(prompt_path), "sha256": prompt_sha256, "bytes": len(original)},
        "provider": "groq", "requested_model": MODEL, "endpoint": ENDPOINT,
        "parameters": {"max_completion_tokens": max_output_tokens, "n": 1,
                       "include_reasoning": False, "stream": False},
        "sdk": {"groq": SDK_VERSION, "httpx": HTTPX_VERSION, "max_retries": 0},
        "timeout_seconds": TIMEOUT_SECONDS,
        "timeout_semantics": "HTTPX per-operation/socket timeout; not a wall-clock deadline",
        "redirects_allowed": False, "tls": "ssl.create_default_context; normal certificate validation",
        "proxy_selection": "current urllib getproxies()['https'] unless proxy_bypass('api.groq.com'); explicit HTTPTransport proxy; trust_env=False",
        "credential_reader": {"path": str(CONFIGURED_READER),
                              "sha256": sha256(CONFIGURED_READER.read_bytes()),
                              "writer_dependency_sha256": sha256(CONFIGURED_READER.with_name(
                                  "research_external_writer.py").read_bytes()),
                              "selected_variable": KEY_ENV},
        "semantic_acceptance": "not_evaluated", "hidden_reasoning_retained": False,
        "historical_failures_replaced": False,
    }
    frozen = json_bytes(plan)
    if key is not None and (key.encode('ascii') in frozen or
            json.dumps(key, ensure_ascii=True)[1:-1].encode('ascii') in frozen):
        raise WriterError('secret_echo_in_plan_no_request')
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / "attempt.json").exists() or (directory / "result.json").exists():
        raise WriterError("attempt_directory_consumed_no_replay")
    lock = directory / "writer.lock"
    try:
        write_new(lock, b"exclusive local freeze/attempt guard\n")
    except FileExistsError:
        raise WriterError("interrupted_or_concurrent_directory_no_replay") from None
    release_lock = False
    try:
        existing = {entry.name for entry in directory.iterdir()}
        expected = {"writer.lock", "plan.json", "plan.sha256", "prompt.input.utf8.txt"}
        if not existing <= expected:
            raise WriterError("unexpected_artifacts_no_overwrite")
        if (directory / "plan.json").exists():
            if ((directory / "plan.json").read_bytes() != frozen
                    or (directory / "prompt.input.utf8.txt").read_bytes() != original
                    or (directory / "plan.sha256").read_bytes() != (sha256(frozen) + "\n").encode("ascii")):
                raise WriterError("incompatible_frozen_plan_no_request")
        else:
            if existing != {"writer.lock"}:
                raise WriterError("partial_freeze_no_overwrite")
            write_new(directory / "prompt.input.utf8.txt", original)
            write_new(directory / "plan.json", frozen)
            write_new(directory / "plan.sha256", (sha256(frozen) + "\n").encode("ascii"))
        base_result = {"schema": "groq-sdk-recovery-result-v1", "provider": "groq",
            "requested_model": MODEL, "prompt_sha256": prompt_sha256, "plan_sha256": sha256(frozen),
            "semantic_acceptance": "not_evaluated", "complete_response": False,
            "termination_complete": False, "public_text_valid": False,
            "live_api_verified": False, "observed_http_requests": 0,
            "raw_response_retained": False, "response_headers_retained": False,
            "hidden_reasoning_retained": False, "credential_values_saved": False}
        if not send:
            release_lock = True
            return dict(base_result, status="dry_run", provenance="planned-official-sdk-call",
                        network_attempted_this_invocation=False)
        with quiet_logging():
            import groq
            import httpx
        if (importlib.metadata.version("groq") != SDK_VERSION
                or importlib.metadata.version("httpx") != HTTPX_VERSION):
            raise WriterError("reviewed_sdk_versions_required")
        proxies = (getproxies if _getproxies is None else _getproxies)()
        bypass = bool((proxy_bypass if _proxy_bypass is None else _proxy_bypass)("api.groq.com"))
        selected_proxy = None if bypass else proxies.get("https")
        if selected_proxy is not None:
            parts = urlsplit(selected_proxy)
            if parts.scheme not in ("http", "https") or not parts.hostname:
                raise WriterError("unsupported_existing_proxy_no_request")
        offline = _transport is not None or _client_factory is not None
        provenance = ("offline-injected-client" if _client_factory is not None else
            "offline-official-sdk-mock-transport" if offline else "official-sdk-call")
        result = dict(base_result, provenance=provenance, started_at_utc=utc_now(),
            network_attempted_this_invocation=False, outcome_unknown=True,
            proxy_route={"matches_current_urllib_selection": True,
                         "configured_https_proxy_selected": bool(selected_proxy),
                         "urllib_bypass_applies": bypass, "addresses_or_credentials_logged": False})
        nonce = uuid.uuid4().hex
        result["attempt_nonce"] = nonce
        write_new(directory / "attempt.json", json_bytes({"schema": "groq-sdk-attempt-v1",
            "attempt_nonce": nonce, "plan_sha256": sha256(frozen), "started_at_utc": result["started_at_utc"],
            "provenance": provenance, "replay_forbidden": True,
            "outcome_unknown_until_result": True}))

        def guard(request):
            if (request.method != "POST" or str(request.url) != ENDPOINT
                    or result["observed_http_requests"] != 0):
                raise WriterError("unexpected_wire_request_blocked")
            body = request.content
            try:
                logical = json.loads(body)
            except Exception:
                raise WriterError("unexpected_wire_body_blocked") from None
            wanted = {"model": MODEL, "messages": [{"role": "user", "content": text}],
                      **plan["parameters"]}
            if (logical != wanted or key.encode("ascii") in body
                    or type(logical.get("n")) is not int
                    or type(logical.get("max_completion_tokens")) is not int
                    or type(logical.get("stream")) is not bool
                    or type(logical.get("include_reasoning")) is not bool):
                raise WriterError("unexpected_wire_body_blocked")
            # Actual SDK-serialized content, without request headers.
            write_new(directory / "request.actual.json", body)
            write_new(directory / "request.actual.sha256", (sha256(body) + "\n").encode("ascii"))
            result["request_sha256"] = sha256(body)
            result["observed_http_requests"] = 1
            result["network_attempted_this_invocation"] = not offline

        http_client = None
        client = None
        try:
            transport = _transport if _transport is not None else httpx.HTTPTransport(
                verify=ssl.create_default_context(), proxy=selected_proxy, retries=0, trust_env=False)
            http_client = httpx.Client(transport=transport, trust_env=False, follow_redirects=False,
                timeout=TIMEOUT_SECONDS, event_hooks={"request": [guard]})
            factory = groq.Groq if _client_factory is None else _client_factory
            with quiet_logging():
                client = factory(api_key=key, base_url=BASE_URL, max_retries=0,
                    timeout=TIMEOUT_SECONDS, http_client=http_client)
                if str(client.base_url).rstrip("/") != BASE_URL:
                    raise WriterError("unexpected_sdk_base_url_no_request")
                raw_response = client.chat.completions.with_raw_response.create(
                    model=MODEL, messages=[{"role": "user", "content": text}],
                    max_completion_tokens=max_output_tokens, n=1, include_reasoning=False, stream=False)
                status = raw_response.status_code
                if type(status) is not int or not 200 <= status < 300:
                    raise WriterError("unexpected_raw_response_status")
                result["http_status"] = status
                result["live_api_verified"] = not offline and result["observed_http_requests"] == 1
                parsed = raw_response.parse()
            if result["observed_http_requests"] != 1:
                raise WriterError("no_guarded_sdk_request_public_not_retained")
            public = public_result(parsed, key, result)
            if public is not None:
                write_new(directory / CONTENT_FILE, public)
                write_new(directory / (CONTENT_FILE + ".sha256"), (sha256(public) + "\n").encode("ascii"))
                result["public_content"] = {"file": CONTENT_FILE, "sha256": sha256(public), "bytes": len(public)}
            else:
                result["public_content"] = None
            result["outcome_unknown"] = False
        except WriterError as error:
            result.update(status=error.args[0], complete_response=False, public_text_valid=False)
        except Exception as error:
            safe_error(error, result)
        finally:
            with quiet_logging():
                try:
                    if client is not None:
                        client.close()
                    elif http_client is not None:
                        http_client.close()
                except Exception:
                    pass
        result["finished_at_utc"] = utc_now()
        encoded = json_bytes(result)
        write_new(directory / "result.json", encoded)
        write_new(directory / "result.sha256", (sha256(encoded) + "\n").encode("ascii"))
        return result
    finally:
        key = None
        if release_lock:
            lock.unlink()


def main(argv=None) -> int:
    try:
        parser = SafeParser(description=__doc__)
        parser.add_argument("--prompt", required=True)
        parser.add_argument("--output-dir", required=True)
        parser.add_argument("--model", required=True)
        parser.add_argument("--max-output-tokens", required=True, type=int)
        parser.add_argument("--prompt-sha256", required=True)
        parser.add_argument("--send", action="store_true")
        result = run(**vars(parser.parse_args(argv)))
        fields = ("status", "provenance", "requested_model", "prompt_sha256", "plan_sha256",
                  "attempt_nonce", "http_status", "complete_response", "termination_complete",
                  "public_text_valid", "semantic_acceptance", "observed_http_requests", "outcome_unknown")
        print(json.dumps({name: result[name] for name in fields if name in result}, sort_keys=True))
        return 0 if result["status"] in {"dry_run", "complete_response"} else 1
    except WriterError as error:
        print(json.dumps({"status": "blocked", "error": error.args[0]}))
        return 2
    except Exception:
        print('{"status":"blocked","error":"local_execution_error_sensitive_details_not_logged"}')
        return 2


if __name__ == "__main__":
    sys.exit(main())
