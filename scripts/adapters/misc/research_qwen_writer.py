"""Plan, then explicitly send one frozen whole-prompt request to official Qwen.

Only --send can use the network. No SDK, retries, continuation, browser session,
cookies, private endpoints, or automatic model mapping are used. --model and one
output-token budget are required; availability/limits depend on the chosen
region and model. The complete UTF-8 prompt is one user message, unchanged.

Example (planning only; use an API model name enabled in your own console)::

  python research_qwen_writer.py --prompt packet.txt --output-dir writer-run-01 \
      --base-url https://dashscope.aliyuncs.com/compatible-mode/v1 \
      --model qwen-plus --max-completion-tokens 16000

Repeat with --send only after reviewing request.json and plan.json. The key is
read exclusively from --api-key-env (default DASHSCOPE_API_KEY), never a file or
command-line value. Planning needs no key; if that environment variable is set,
its value is checked locally to block accidental credential copies in artifacts.
The same output directory permits at most one transport
call. A prior attempt, including a timeout, is never retried automatically.
Re-running a completed attempt verifies/reuses its original result. Use a new
directory for a deliberate new attempt; this is not server-side idempotency.

Artifacts: prompt.utf8.txt, exact wire request.json (no auth headers), plan.json,
attempt.json, result.json and result.sha256. message.content.raw.txt and its .sha256 contain
the first choice's *public string content* exactly, without trimming or added
newlines. Reasoning fields and the raw HTTP body are never persisted. A stop
response with nonempty public text is transport-complete only, not evidence of
article quality, citation support, or satisfaction of a length contract.

If a sibling .freeze.json exists, its sha256_lf must match the actual bytes.
--prompt-sha256 optionally enforces an independently recorded prompt hash.
Without either binding, the immutable snapshot/hash freezes this invocation.

Official sources checked 2026-11-12:
https://help.aliyun.com/zh/model-studio/qwen-api-via-openai-chat-completions/
https://help.aliyun.com/zh/model-studio/get-api-key
https://help.aliyun.com/zh/model-studio/regions
https://help.aliyun.com/zh/model-studio/api-compatibility-upgrade-notice

Python tests may inject a transport into run(). Those results are always marked
offline-injected-transport and live_api_verified=false, never online evidence.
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
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
from typing import Callable, Mapping
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


SCHEMA = "research-qwen-writer-v1"
REGIONS = ("cn-beijing", "ap-southeast-1", "us-east-1", "eu-central-1",
           "ap-northeast-1", "cn-hongkong")
LEGACY_HOSTS = {
    "dashscope.aliyuncs.com": "cn-beijing",
    "dashscope-intl.aliyuncs.com": "ap-southeast-1",
    "dashscope-us.aliyuncs.com": "us-east-1",
    "cn-hongkong.dashscope.aliyuncs.com": "cn-hongkong",
}
CONTENT_FILE = "message.content.raw.txt"
CONTENT_HASH_FILE = "message.content.raw.sha256"
ARTIFACT_NAMES = ("prompt.utf8.txt", "request.json", "plan.json", "attempt.json",
                  "result.json", "result.sha256", CONTENT_FILE, CONTENT_HASH_FILE, "writer.lock")
SCOPE = ("Response termination and byte integrity only; not semantic article "
         "completeness, source truth, prose quality or editorial acceptance.")


class QwenWriterError(ValueError):
    """A static error code; never embed input values, exceptions, or secrets."""


@dataclass(frozen=True)
class TransportResponse:
    status: int
    body: bytes
    body_complete: bool = True


Transport = Callable[[str, bytes, Mapping[str, str], float], TransportResponse]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: object, *, pretty: bool = False) -> bytes:
    options = {"ensure_ascii": False, "sort_keys": True, "allow_nan": False}
    if pretty:
        return (json.dumps(value, indent=2, **options) + "\n").encode("utf-8")
    return json.dumps(value, separators=(",", ":"), **options).encode("utf-8")


def endpoint(base_url: str) -> tuple[str, str]:
    """Allow only documented official HTTPS Chat base URLs, no overrides."""
    if not isinstance(base_url, str) or re.search(r"[\s\x00-\x20\\]", base_url):
        raise QwenWriterError("invalid_official_base_url")
    try:
        parsed = urlsplit(base_url)
        host = parsed.hostname
    except ValueError:
        raise QwenWriterError("invalid_official_base_url") from None
    if (parsed.scheme != "https" or not host or parsed.netloc != host
            or parsed.query or parsed.fragment
            or parsed.path not in ("/compatible-mode/v1", "/compatible-mode/v1/")):
        raise QwenWriterError("invalid_official_base_url")
    region = LEGACY_HOSTS.get(host)
    if region is None:
        match = re.fullmatch(
            r"([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)\.([a-z0-9-]+)\.maas\.aliyuncs\.com",
            host)
        # Trial domains are official but not production endpoints for this adapter.
        if not match or match[1] == "trial" or match[2] not in REGIONS:
            raise QwenWriterError("invalid_official_base_url")
        region = match[2]
    return "https://" + host + "/compatible-mode/v1/chat/completions", region


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def official_transport(url: str, body: bytes, headers: Mapping[str, str],
                       timeout: float) -> TransportResponse:
    # Validate again at the credential-bearing boundary. Do not use ambient
    # proxies, custom redirect policies, or a user-supplied requests session.
    base = url.removesuffix("/chat/completions")
    if endpoint(base)[0] != url:
        raise QwenWriterError("invalid_official_base_url")
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    request = Request(url, data=body, headers=dict(headers), method="POST")
    try:
        with opener.open(request, timeout=timeout) as response:
            try:
                return TransportResponse(response.status, response.read())
            except Exception:
                # Preserve a received status even if the long response breaks
                # during reading. No partial bytes may masquerade as an original.
                return TransportResponse(response.status, b"", body_complete=False)
    except HTTPError as error:
        # Includes blocked redirects. The caller saves status/hash, not text,
        # headers, Location, exception messages, or credential-bearing requests.
        try:
            try:
                return TransportResponse(error.code, error.read())
            except Exception:
                return TransportResponse(error.code, b"", body_complete=False)
        finally:
            error.close()


def _same_or_absent(path: Path, value: bytes) -> None:
    if path.exists() and (not path.is_file() or path.read_bytes() != value):
        raise QwenWriterError("different_existing_artifact_preserved")


def _write_new(path: Path, value: bytes) -> None:
    try:
        with path.open("xb") as stream:
            stream.write(value)
    except FileExistsError:
        _same_or_absent(path, value)


@contextmanager
def _locked(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / "writer.lock"
    try:
        stream = lock.open("xb")
    except FileExistsError:
        raise QwenWriterError("output_locked_inspect_prior_process") from None
    try:
        with stream:
            stream.write(b"Exclusive Qwen writer operation; inspect before recovery.\n")
        yield
    finally:
        lock.unlink()


def _contains_key(value: bytes, key: str) -> bool:
    # Keys are printable ASCII. Check both literal and JSON-escaped forms.
    return (key.encode("ascii") in value
            or json.dumps(key, ensure_ascii=False)[1:-1].encode("ascii") in value)


def _load_key(env_name: str, environ: Mapping[str, str], *, required: bool) -> str | None:
    key = environ.get(env_name)
    if not key:
        if required:
            raise QwenWriterError("missing_api_key_environment_variable")
        return None
    if not re.fullmatch(r"[!-~]+", key):
        raise QwenWriterError("invalid_api_key_environment_value")
    return key


def _existing_result(directory: Path, plan: dict, provenance: str) -> dict | None:
    result_path = directory / "result.json"
    if not result_path.exists():
        if any((directory / name).exists() for name in
               ("attempt.json", "result.sha256", CONTENT_FILE, CONTENT_HASH_FILE)):
            raise QwenWriterError("previous_attempt_preserved_no_automatic_retry")
        return None
    try:
        original_result = result_path.read_bytes()
        if ((directory / "result.sha256").read_bytes()
                != (sha256(original_result) + "\n").encode("ascii")):
            raise ValueError
        result = json.loads(original_result)
        attempt = json.loads((directory / "attempt.json").read_bytes())
        if (result["schema"] != SCHEMA or result["request_sha256"] != plan["request_sha256"]
                or attempt["request_sha256"] != plan["request_sha256"]
                or result["provenance"] != provenance or attempt["provenance"] != provenance):
            raise ValueError
        content = result["public_content"]
        if content is not None:
            raw = (directory / CONTENT_FILE).read_bytes()
            expected = content["sha256"]
            if (sha256(raw) != expected or len(raw) != content["bytes"]
                    or (directory / CONTENT_HASH_FILE).read_bytes()
                    != (expected + "\n").encode("ascii")):
                raise ValueError
        elif any((directory / name).exists() for name in (CONTENT_FILE, CONTENT_HASH_FILE)):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError, UnicodeError):
        raise QwenWriterError("existing_result_integrity_or_provenance_failure") from None
    return {**result, "reused_existing_result": True}


def _numeric_usage(value: object) -> dict:
    if not isinstance(value, dict):
        return {}
    # Numeric, documented token counters only; never persist arbitrary strings.
    names = ("prompt_tokens", "completion_tokens", "total_tokens", "reasoning_tokens",
             "text_tokens", "cached_tokens", "audio_tokens", "image_tokens", "video_tokens")
    result = {name: value[name] for name in names
              if type(value.get(name)) is int and value[name] >= 0}
    for name in ("completion_tokens_details", "prompt_tokens_details"):
        nested = _numeric_usage(value.get(name))
        if nested:
            result[name] = nested
    return result


def _interpret(response: TransportResponse, result: dict, key: str) -> bytes | None:
    result.update(http_status=response.status, response_body_complete=response.body_complete,
                  response_bytes=len(response.body) if response.body_complete else None,
                  response_sha256=sha256(response.body) if response.body_complete else None)
    if not 200 <= response.status < 300:
        result["status"] = "redirect_blocked" if 300 <= response.status < 400 else "http_error"
        return None
    if not response.body_complete:
        result["status"] = "incomplete_http_body"
        result["outcome_unknown"] = True
        return None
    try:
        payload = json.loads(response.body.decode("utf-8"))
        choice = payload["choices"][0]
        message = choice["message"]
        finish = choice.get("finish_reason")
        if not isinstance(message, dict) or (finish is not None and not isinstance(finish, str)):
            raise ValueError
        public = message.get("content")
        if public is not None and not isinstance(public, str):
            raise ValueError
        encoded = public.encode("utf-8") if isinstance(public, str) else None
        # Never edit a leaked key out of an alleged raw original: reject saving
        # the entire public content instead. Reasoning never reaches an artifact.
        if ((encoded is not None and _contains_key(encoded, key))
                or (isinstance(finish, str) and _contains_key(finish.encode("utf-8"), key))):
            result["status"] = "credential_echo_blocked"
            return None
        result["finish_reason"] = finish
        result["usage"] = _numeric_usage(payload.get("usage"))
        if encoded is not None:
            result["public_content"] = {
                "file": CONTENT_FILE, "hash_file": CONTENT_HASH_FILE,
                "sha256": sha256(encoded), "bytes": len(encoded), "characters": len(public),
            }
        if not isinstance(public, str) or not public.strip():
            result["status"] = "incomplete_no_public_content"
        elif finish == "length":
            result["status"] = "incomplete_length"
        elif (finish != "stop" or message.get("tool_calls")
              or message.get("refusal") or message.get("role") != "assistant"):
            result["status"] = "incomplete_finish_or_message"
        else:
            result["status"] = "complete_response"
            result["complete_response"] = True
            result["live_api_verified"] = result["provenance"] == "official-api-call"
        return encoded
    except (ValueError, KeyError, IndexError, TypeError, UnicodeError, RecursionError):
        result["status"] = "protocol_error"
        return None


def run(prompt: str | Path, output_dir: str | Path, *, base_url: str, model: str,
        max_completion_tokens: int | None = None, max_tokens: int | None = None,
        api_key_env: str = "DASHSCOPE_API_KEY", send: bool = False,
        prompt_sha256: str | None = None, thinking: str = "provider-default",
        timeout: float = 300.0, transport: Transport | None = None,
        environ: Mapping[str, str] | None = None) -> dict:
    """Execute a real plan/send workflow; transport injection is offline-only."""
    url, region = endpoint(base_url)
    if (not isinstance(model, str) or not re.fullmatch(r"qwen[A-Za-z0-9._:-]*", model, re.I)):
        raise QwenWriterError("explicit_qwen_api_model_required")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", api_key_env):
        raise QwenWriterError("invalid_api_key_environment_name")
    if ((max_completion_tokens is None) == (max_tokens is None)
            or any(value is not None and (type(value) is not int or value <= 0)
                   for value in (max_completion_tokens, max_tokens))):
        raise QwenWriterError("one_positive_output_token_budget_required")
    if thinking not in ("on", "off", "provider-default"):
        raise QwenWriterError("invalid_thinking_setting")
    if not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise QwenWriterError("positive_finite_timeout_required")
    directory, prompt_path = Path(output_dir).resolve(), Path(prompt).resolve()
    if prompt_path in {directory / name for name in ARTIFACT_NAMES}:
        raise QwenWriterError("input_and_output_must_be_separate")
    original = prompt_path.read_bytes()
    text = original.decode("utf-8")  # No strip, BOM removal, normalization, slicing or token estimate.
    if not text.strip():
        raise QwenWriterError("empty_prompt")
    prompt_hash = sha256(original)
    if prompt_sha256 is not None and (not re.fullmatch(r"[a-fA-F0-9]{64}", prompt_sha256)
                                      or prompt_sha256.lower() != prompt_hash):
        raise QwenWriterError("prompt_hash_mismatch")
    binding = {"kind": "snapshot-only"}
    freeze_path = prompt_path.with_suffix(".freeze.json")
    if freeze_path.exists():
        try:
            frozen = freeze_path.read_bytes()
            if json.loads(frozen)["sha256_lf"] != prompt_hash:
                raise ValueError
        except (ValueError, KeyError, TypeError, UnicodeError):
            raise QwenWriterError("frozen_packet_hash_mismatch") from None
        binding = {"kind": "packet-manifest", "manifest_sha256": sha256(frozen)}
    if prompt_sha256 is not None:
        binding["expected_sha256_verified"] = True
    payload = {"model": model, "messages": [{"role": "user", "content": text}], "stream": False}
    budget = "max_completion_tokens" if max_completion_tokens is not None else "max_tokens"
    payload[budget] = max_completion_tokens if max_completion_tokens is not None else max_tokens
    if thinking != "provider-default":
        payload["enable_thinking"] = thinking == "on"
    wire = json_bytes(payload)
    request_hash = sha256(b"POST\n" + url.encode("ascii") + b"\n" + wire)
    plan = {
        "schema": SCHEMA, "provider": "Alibaba Cloud Model Studio / Qwen",
        "method": "POST", "endpoint": url, "region": region, "model": model,
        "api_key_env": api_key_env, "authorization": "Bearer; environment only; never persisted",
        "prompt": {"file": "prompt.utf8.txt", "bytes": len(original),
                   "characters": len(text), "sha256": prompt_hash, "freeze_binding": binding},
        "payload_file": "request.json", "payload_bytes": len(wire), "payload_sha256": sha256(wire),
        "request_sha256": request_hash, "output_budget": {budget: payload[budget]},
        "thinking": thinking, "timeout_seconds": timeout, "stream": False,
        "automatic_retries": 0, "redirects_allowed": False, "prompt_truncated": False,
        "model_mapping": "Explicit API identifier; no equivalence to a Qwen web model is asserted",
        "scope": SCOPE,
    }
    artifacts = {"prompt.utf8.txt": original, "request.json": wire,
                 "plan.json": json_bytes(plan, pretty=True)}
    # Dry planning does not require a credential, but an already configured key
    # must not be copied into shareable plans through a mistakenly pasted prompt.
    key = _load_key(api_key_env, os.environ if environ is None else environ, required=send)
    if key is not None:
        if any(_contains_key(value, key) for value in artifacts.values()):
            raise QwenWriterError("credential_in_planned_artifact_blocked")
    provenance = "official-api-call" if transport is None else "offline-injected-transport"
    with _locked(directory):
        # Preflight every artifact before writing any of them. Preserve inputs,
        # incompatible plans and completed originals, including across reruns.
        for name, value in artifacts.items():
            _same_or_absent(directory / name, value)
        for name, value in artifacts.items():
            _write_new(directory / name, value)
        if not send:
            return {"schema": SCHEMA, "status": "dry_run", "request_sha256": request_hash,
                    "prompt_sha256": prompt_hash, "network_called": False,
                    "previous_attempt_exists": (directory / "attempt.json").exists(),
                    "scope": SCOPE}
        previous = _existing_result(directory, plan, provenance)
        if previous is not None:
            if _contains_key(json_bytes(previous), key):
                raise QwenWriterError("credential_in_existing_result_blocked")
            return previous
        attempt = {"schema": SCHEMA, "request_sha256": request_hash, "provenance": provenance,
                   "started_at_utc": datetime.now(timezone.utc).isoformat(),
                   "policy": "One transport call; no automatic retries or continuation"}
        _write_new(directory / "attempt.json", json_bytes(attempt, pretty=True))
        result = {"schema": SCHEMA, "request_sha256": request_hash, "prompt_sha256": prompt_hash,
                  "provenance": provenance, "live_api_verified": False,
                  "transport_calls": 1, "automatic_retries": 0, "complete_response": False,
                  "finish_reason": None, "public_content": None, "usage": {},
                  "scope": SCOPE, "status": "transport_error", "outcome_unknown": False}
        raw = None
        try:
            response = (official_transport if transport is None else transport)(
                url, wire, {"Authorization": "Bearer " + key, "Content-Type": "application/json",
                            "Accept": "application/json"}, float(timeout))
            if (not isinstance(response, TransportResponse) or type(response.status) is not int
                    or not 100 <= response.status <= 599 or not isinstance(response.body, bytes)
                    or type(response.body_complete) is not bool):
                result["status"] = "invalid_transport_response"
            else:
                raw = _interpret(response, result, key)
        except Exception:
            # Exception messages can include URLs, headers, payloads or the key.
            # A timeout/disconnect can follow a billable upstream acceptance.
            result["outcome_unknown"] = True
        serialized = json_bytes(result, pretty=True)
        if _contains_key(serialized, key):
            raise QwenWriterError("credential_in_result_blocked")
        if raw is not None:
            _write_new(directory / CONTENT_FILE, raw)
            _write_new(directory / CONTENT_HASH_FILE, (sha256(raw) + "\n").encode("ascii"))
        _write_new(directory / "result.json", serialized)
        _write_new(directory / "result.sha256", (sha256(serialized) + "\n").encode("ascii"))
        return result


class _SafeParser(argparse.ArgumentParser):
    def error(self, message):
        # Do not echo unknown command-line values, which may contain a pasted key.
        self.exit(2, "Invalid command line. Use --help; never pass an API key as an argument.\n")


def main(argv: list[str] | None = None) -> int:
    parser = _SafeParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    budget = parser.add_mutually_exclusive_group(required=True)
    budget.add_argument("--max-completion-tokens", type=int)
    budget.add_argument("--max-tokens", type=int)
    parser.add_argument("--api-key-env", default="DASHSCOPE_API_KEY")
    parser.add_argument("--prompt-sha256")
    parser.add_argument("--thinking", choices=("on", "off", "provider-default"), default="provider-default")
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument("--send", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = run(**vars(args))
    except QwenWriterError as error:
        print(json.dumps({"status": "blocked", "error": error.args[0]}))
        return 2
    except (OSError, UnicodeError, ValueError, RecursionError):
        print(json.dumps({"status": "blocked", "error": "input_or_artifact_error"}))
        return 2
    # Body, reasoning, credentials, paths, error text and full response stay out
    # of console output. Exact public content is available only in its artifact.
    summary = {name: result[name] for name in (
        "status", "request_sha256", "prompt_sha256", "provenance", "live_api_verified",
        "complete_response", "http_status", "reused_existing_result", "outcome_unknown") if name in result}
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] in ("dry_run", "complete_response") else 1


if __name__ == "__main__":
    sys.exit(main())
