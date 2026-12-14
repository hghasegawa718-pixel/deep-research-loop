"""Freeze a complete UTF-8 prompt; explicitly send at most one external request.

Standard library only. Dry-run is the default. Only --send reads the selected
provider's key as a required credential and invokes a transport. Fixed official
endpoints, exact model IDs, no redirects, retries, continuation, model fallback,
SDK, browser session, proxy modification, or TLS override. Existing ambient proxy
settings are respected by urllib's default opener.

Provider / exact model / environment variable:
  gemini / gemini-3.8-flash / GEMINI_API_KEY
  openrouter / baidu/ernie-5.5-flash-preview:free / OPENROUTER_API_KEY
  groq / openai/gpt-oss-120b / GROQ_API_KEY

--max-output-tokens is required. It maps to each protocol's documented output
budget; it does not guarantee visible length or free billing. Account billing,
quotas, routing and provider terms apply. OpenRouter requires the exact :free
identifier and disables provider fallbacks; no paid or alternate model is used.
Hiding returned reasoning is not disabling or capping reasoning. In particular,
OpenRouter reasoning.exclude=true still permits reasoning to consume the shared
max_tokens budget. Check current model metadata and leave room for public text;
this adapter neither selects a reasoning effort nor increases budgets or retries.

The output directory is one attempt, not server-side idempotency. A random local
nonce and the frozen plan are persisted before sending. attempt.json is fsynced
before the transport call. A timeout or abandoned attempt is never replayed from
that directory. A new directory means an intentional new attempt and may incur
another provider charge. Reusing a completed result verifies artifact hashes and
provenance; it makes no network call. Offline-injected transports are always
marked offline and cannot be reused as live evidence.

Only public text is saved, as UTF-8 without trimming, normalization or added
newlines. Gemini non-thought text parts are joined in original order with no
separator, with per-part byte hashes recorded. Reasoning, thought signatures,
raw HTTP bodies, error messages, response headers and credentials are not saved.
Unexpected failures retain only a fixed transport_error_category derived from
known exception types or allowlisted OS codes, without saving their raw values.
The returned model/modelVersion is a provider-reported label, not weight proof.
Termination, public-text presence and semantic/editorial acceptance are separate.

Official protocol references checked 2026-11-12 are recorded in README.json.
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
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import ssl
import sys
import time
from typing import Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
import uuid


SCHEMA = "research-external-writer-v1"
CONTENT_FILE = "message.content.raw.txt"
CONTENT_HASH_FILE = "message.content.raw.sha256"
ARTIFACT_NAMES = frozenset(("prompt.utf8.txt", "request.json", "plan.json", "attempt.json",
                            "result.json", "result.sha256", CONTENT_FILE,
                            CONTENT_HASH_FILE, "writer.lock"))
PROVIDERS = {
    "gemini": {
        "model": "gemini-3.8-flash", "key_env": "GEMINI_API_KEY",
        "endpoint": "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
        "protocol": "gemini-generateContent", "model_field": "modelVersion",
    },
    "openrouter": {
        "model": "baidu/ernie-5.5-flash-preview:free", "key_env": "OPENROUTER_API_KEY",
        "endpoint": "https://openrouter.ai/api/v1/chat/completions",
        "protocol": "openrouter-chat-completions", "model_field": "model",
    },
    "groq": {
        "model": "openai/gpt-oss-120b", "key_env": "GROQ_API_KEY",
        "endpoint": "https://api.groq.com/openai/v1/chat/completions",
        "protocol": "groq-chat-completions", "model_field": "model",
    },
}
SCOPE = ("Protocol termination and exact public-text byte integrity only; semantic "
         "completeness, requested length, source support and editorial quality are not evaluated.")
MAX_RESPONSE_BYTES = 64 * 1024 * 1024
MAX_HTTP_ERROR_BYTES = 64 * 1024
TRANSPORT_ERROR_CATEGORIES = frozenset({"timeout", "dns_resolution_error",
    "tls_certificate_error", "tls_error", "connection_refused", "connection_reset",
    "connection_aborted", "connection_unreachable", "connection_error", "os_error",
    "url_error", "other_exception"})
TRANSPORT_ERRNO_CATEGORIES = {
    errno.ETIMEDOUT: "timeout", 10060: "timeout",
    errno.ECONNREFUSED: "connection_refused", 10061: "connection_refused",
    errno.ECONNRESET: "connection_reset", 10054: "connection_reset",
    errno.ECONNABORTED: "connection_aborted", 10053: "connection_aborted",
    errno.ENETUNREACH: "connection_unreachable", 10051: "connection_unreachable",
    errno.EHOSTUNREACH: "connection_unreachable", 10065: "connection_unreachable",
    11001: "dns_resolution_error", 11002: "dns_resolution_error",
    11003: "dns_resolution_error", 11004: "dns_resolution_error",
}
GOOGLE_ERROR_STATUSES = frozenset({"CANCELLED", "UNKNOWN", "INVALID_ARGUMENT", "DEADLINE_EXCEEDED",
    "NOT_FOUND", "ALREADY_EXISTS", "PERMISSION_DENIED", "UNAUTHENTICATED", "RESOURCE_EXHAUSTED",
    "FAILED_PRECONDITION", "ABORTED", "OUT_OF_RANGE", "UNIMPLEMENTED", "INTERNAL", "UNAVAILABLE", "DATA_LOSS"})
GOOGLE_ERROR_INFO_REASONS = frozenset({"FREE_TIER_VERIFICATION_REQUIRED", "FREE_TIER_RESTRICTED",
    "API_KEY_INVALID", "API_KEY_EXPIRED", "API_KEY_SERVICE_BLOCKED", "API_KEY_HTTP_REFERRER_BLOCKED",
    "API_KEY_IP_ADDRESS_BLOCKED", "API_KEY_ANDROID_APP_BLOCKED", "API_KEY_IOS_APP_BLOCKED",
    "SERVICE_DISABLED", "BILLING_DISABLED", "CONSUMER_INVALID", "CONSUMER_SUSPENDED",
    "RATE_LIMIT_EXCEEDED", "RESOURCE_QUOTA_EXCEEDED", "ACCESS_TOKEN_EXPIRED",
    "ACCESS_TOKEN_SCOPE_INSUFFICIENT", "IAM_PERMISSION_DENIED", "LOCATION_POLICY_VIOLATED"})
HTTP_ERROR_CATEGORIES = frozenset({"unclassified_http_error", "google_api_error", "non_json_error",
    "redirect_rejected", "error_body_limit_reached", "error_body_read_failure",
    "invalid_projection_discarded", "secret_reflection_blocked"})
HTTP_ERROR_MARKERS = frozenset({"location_policy_marker", "free_tier_marker", "verification_marker",
    "billing_marker", "unsupported_field_marker", "leaked_key_marker", "mentions_candidate_count",
    "mentions_thinking_config", "mentions_include_thoughts", "mentions_max_output_tokens"})
HTTP_ERROR_FIELD_NAMES = {
    "mentions_candidate_count": ("candidatecount", "candidate_count"),
    "mentions_thinking_config": ("thinkingconfig", "thinking_config"),
    "mentions_include_thoughts": ("includethoughts", "include_thoughts"),
    "mentions_max_output_tokens": ("maxoutputtokens", "max_output_tokens"),
}


class ExternalWriterError(ValueError):
    """Static error codes only; never interpolate user data or exception text."""


@dataclass(frozen=True)
class TransportResponse:
    status: int
    body: bytes
    body_complete: bool = True
    read_failure_kind: str | None = None
    error_body_discarded: bool = False
    http_error_projection: dict | None = None


Transport = Callable[[str, bytes, Mapping[str, str], float], TransportResponse]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: object, *, pretty: bool = False) -> bytes:
    options = {"ensure_ascii": False, "sort_keys": True, "allow_nan": False}
    if pretty:
        return (json.dumps(value, indent=2, **options) + "\n").encode("utf-8")
    return json.dumps(value, separators=(",", ":"), **options).encode("utf-8")


def _is_timeout(error: BaseException) -> bool:
    return isinstance(error, TimeoutError) or (
        isinstance(error, URLError) and isinstance(error.reason, TimeoutError))


def _transport_error_category(error: BaseException) -> str:
    """Bounded type/code projection, never exception text, args or raw codes.

    The caller's catch also covers response validation/interpretation; this label
    describes the exception type and is not proof of a network stage or cause.
    """
    try:
        if isinstance(error, HTTPError):
            return "other_exception"  # The official transport handles HTTP separately.
        wrapped = isinstance(error, URLError)
        cause = error
        if wrapped:
            reason = error.reason
            if not isinstance(reason, BaseException) or isinstance(reason, HTTPError):
                return "url_error"
            cause = reason  # At most one hop; never inspect a string or nested wrapper.
        if isinstance(cause, TimeoutError):
            return "timeout"
        if isinstance(cause, socket.gaierror):
            return "dns_resolution_error"
        if isinstance(cause, ssl.SSLCertVerificationError):
            return "tls_certificate_error"
        if isinstance(cause, ssl.SSLError):
            return "tls_error"
        if isinstance(cause, ConnectionRefusedError):
            return "connection_refused"
        if isinstance(cause, ConnectionResetError):
            return "connection_reset"
        if isinstance(cause, ConnectionAbortedError):
            return "connection_aborted"
        if isinstance(cause, ConnectionError):
            return "connection_error"
        if isinstance(cause, URLError):
            return "url_error"
        if isinstance(cause, OSError):
            for code in (cause.errno, getattr(cause, "winerror", None)):
                if type(code) is int and code in TRANSPORT_ERRNO_CATEGORIES:
                    return TRANSPORT_ERRNO_CATEGORIES[code]
            return "os_error"
        return "url_error" if wrapped else "other_exception"
    except Exception:
        return "other_exception"


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _project_http_error(raw: bytes, status: int, *, google: bool) -> dict:
    """In-memory projection only: fixed labels/booleans, never error text."""
    if 300 <= status < 400:
        return {"category": "redirect_rejected"}
    if len(raw) >= MAX_HTTP_ERROR_BYTES:
        return {"category": "error_body_limit_reached"}
    if not google:
        return {"category": "unclassified_http_error"}
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeError, RecursionError):
        return {"category": "non_json_error"}
    error = payload.get("error") if isinstance(payload, dict) else None
    if not isinstance(error, dict):
        return {"category": "unclassified_http_error"}
    projection = {"category": "google_api_error"}
    google_status = error.get("status")
    if isinstance(google_status, str) and google_status in GOOGLE_ERROR_STATUSES:
        projection["google_status"] = google_status
    reasons = set()
    field_texts = []
    details = error.get("details")
    if isinstance(details, list):
        for detail in details:
            if (isinstance(detail, dict)
                    and detail.get("@type") == "type.googleapis.com/google.rpc.ErrorInfo"):
                reason = detail.get("reason")
                if isinstance(reason, str) and reason in GOOGLE_ERROR_INFO_REASONS:
                    reasons.add(reason)
            if (isinstance(detail, dict)
                    and detail.get("@type") == "type.googleapis.com/google.rpc.BadRequest"):
                violations = detail.get("fieldViolations")
                if isinstance(violations, list):
                    for violation in violations:
                        field = violation.get("field") if isinstance(violation, dict) else None
                        if isinstance(field, str):
                            field_texts.append(field.lower())
    if reasons:
        projection["error_info_reasons"] = sorted(reasons)
    message = error.get("message")
    if isinstance(message, str):
        # Markers record exact phrase presence, not an established cause.
        text = message.lower()
        field_texts.append(text)
        phrases = {
            "location_policy_marker": ("user location is not supported for the api use",
                "gemini api is not available in your region", "gemini api is not available in your country"),
            "free_tier_marker": ("free tier is not available in your country",
                "free tier is not available in your region", "not eligible for the gemini api free tier",
                "free tier is restricted", "free_tier_restricted"),
            "verification_marker": ("free_tier_verification_required",
                "verification is required to use the free tier", "verification required to use the free tier",
                "must be verified before it can use the gemini api free tier",
                "account verification required to restore access"),
            "billing_marker": ("billing must be enabled", "please enable billing", "billing is not enabled",
                "billing account is disabled", "requires billing to be enabled"),
        }
        for name, known in phrases.items():
            if any(phrase in text for phrase in known):
                projection[name] = True
        if "unknown name " in text and "cannot find field" in text:
            projection["unsupported_field_marker"] = True
        if "your api key was reported as leaked. please use another api key." in text:
            projection["leaked_key_marker"] = True
    for marker, names in HTTP_ERROR_FIELD_NAMES.items():
        if any(re.search(r"(?<![a-z0-9_])(?:" + "|".join(names) + r")(?![a-z0-9_])", text)
               for text in field_texts):
            projection[marker] = True
    # A shaped but wholly unknown error retains only a generic category.
    if len(projection) == 1:
        projection["category"] = "unclassified_http_error"
    return projection


def _validated_http_error_projection(value: object, key: str) -> dict:
    """Reject arbitrary injected fields and credential reflection at interpretation."""
    invalid = {"category": "invalid_projection_discarded"}
    if (not isinstance(value, dict) or not set(value) <=
            ({"category", "google_status", "error_info_reasons"} | HTTP_ERROR_MARKERS)
            or not isinstance(value.get("category"), str)
            or value["category"] not in HTTP_ERROR_CATEGORIES):
        return invalid
    result = {"category": value["category"]}
    if "google_status" in value:
        status = value["google_status"]
        if not isinstance(status, str) or status not in GOOGLE_ERROR_STATUSES:
            return invalid
        result["google_status"] = status
    if "error_info_reasons" in value:
        reasons = value["error_info_reasons"]
        if (not isinstance(reasons, list) or len(reasons) > len(GOOGLE_ERROR_INFO_REASONS)
                or any(not isinstance(reason, str) or reason not in GOOGLE_ERROR_INFO_REASONS
                       for reason in reasons)):
            return invalid
        result["error_info_reasons"] = sorted(set(reasons))
    for name in HTTP_ERROR_MARKERS:
        if name in value:
            if type(value[name]) is not bool:
                return invalid
            result[name] = value[name]
    if _contains_key(json_bytes(result), key):
        return {"category": "secret_reflection_blocked"}
    return result


def official_transport(url: str, body: bytes, headers: Mapping[str, str],
                       timeout: float) -> TransportResponse:
    """One POST using system proxy settings and normal certificate validation."""
    if url not in {value["endpoint"] for value in PROVIDERS.values()}:
        raise ExternalWriterError("invalid_official_endpoint")
    # Do not supply ProxyHandler({}): ambient user proxies must remain effective.
    opener = build_opener(_NoRedirect())
    request = Request(url, data=body, headers=dict(headers), method="POST")
    try:
        with opener.open(request, timeout=timeout) as response:
            try:
                expected = getattr(response, "length", None)
                if type(expected) is int and expected > MAX_RESPONSE_BYTES:
                    return TransportResponse(response.status, b"", False, "size_limit")
                value = response.read(MAX_RESPONSE_BYTES + 1)
                if len(value) > MAX_RESPONSE_BYTES:
                    return TransportResponse(response.status, b"", False, "size_limit")
                # HTTPResponse.read(amt) can silently return short on premature
                # EOF, even when Content-Length says bytes are still missing.
                # Inspect only the numeric remaining-length state, save no header.
                remaining = getattr(response, "length", None)
                if type(remaining) is int and remaining > 0:
                    return TransportResponse(response.status, b"", False, "read_failure")
                return TransportResponse(response.status, value)
            except Exception as error:
                # IncompleteRead.partial and exception messages may contain private
                # fields. Discard them instead of presenting them as an original.
                kind = "timeout" if _is_timeout(error) else "read_failure"
                return TransportResponse(response.status, b"", False, kind)
    except HTTPError as error:
        # Includes refused redirects. At most 64 KiB is inspected in memory;
        # only validated fixed enums/booleans survive, never the original body.
        try:
            try:
                raw = error.read(MAX_HTTP_ERROR_BYTES)
                projection = _project_http_error(raw, error.code,
                    google=url == PROVIDERS["gemini"]["endpoint"])
                raw = None
            except Exception:
                projection = {"category": "error_body_read_failure"}
            return TransportResponse(error.code, b"", False, error_body_discarded=True,
                                     http_error_projection=projection)
        finally:
            error.close()


def _contains_key(value: bytes, key: str) -> bool:
    return (key.encode("ascii") in value
            or json.dumps(key, ensure_ascii=False)[1:-1].encode("ascii") in value)


def _load_key(name: str, environ: Mapping[str, str], required: bool) -> str | None:
    value = environ.get(name)  # Exactly one provider-specific variable, never enumerate.
    if not value:
        if required:
            raise ExternalWriterError("missing_api_key_environment_variable")
        return None
    if not isinstance(value, str) or not re.fullmatch(r"[!-~]+", value):
        raise ExternalWriterError("invalid_api_key_environment_value")
    return value


def _same_or_absent(path: Path, expected: bytes) -> None:
    if path.exists() and (not path.is_file() or path.read_bytes() != expected):
        raise ExternalWriterError("different_existing_artifact_preserved")


def _write_new(path: Path, value: bytes) -> None:
    try:
        with path.open("xb") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        _same_or_absent(path, value)


@contextmanager
def _locked(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    if not directory.is_dir() or directory.is_symlink():
        raise ExternalWriterError("invalid_output_directory")
    if any(path.name not in ARTIFACT_NAMES or path.is_symlink() for path in directory.iterdir()):
        raise ExternalWriterError("output_directory_contains_unrelated_or_linked_artifacts")
    lock = directory / "writer.lock"
    try:
        stream = lock.open("xb")
    except FileExistsError:
        raise ExternalWriterError("output_locked_inspect_prior_process") from None
    try:
        with stream:
            stream.write(b"Exclusive external writer operation; inspect before recovery.\n")
            stream.flush()
            os.fsync(stream.fileno())
        yield
    finally:
        lock.unlink()


def _nonce(directory: Path, requested: str | None) -> str:
    if requested is not None and (not isinstance(requested, str)
                                  or not re.fullmatch(r"[a-f0-9]{32}", requested)):
        raise ExternalWriterError("nonce_must_be_32_lowercase_hex_characters")
    existing = directory / "plan.json"
    if existing.exists():
        try:
            value = json.loads(existing.read_bytes())["attempt_nonce"]
            if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{32}", value):
                raise ValueError
        except (ValueError, KeyError, TypeError, UnicodeError, OSError):
            raise ExternalWriterError("existing_plan_invalid_preserved") from None
        if requested is not None and value != requested:
            raise ExternalWriterError("different_existing_nonce_preserved")
        return value
    return requested or uuid.uuid4().hex


def _safe_label(value: object, key: str, *, max_length: int = 200) -> str | None:
    if (not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._:/-]{1," + str(max_length) + r"}", value)
            or _contains_key(value.encode("utf-8"), key)):
        return None
    return value


def _usage(value: object, provider: str) -> dict:
    if not isinstance(value, dict):
        return {}
    names = (("promptTokenCount", "cachedContentTokenCount", "candidatesTokenCount",
              "thoughtsTokenCount", "totalTokenCount", "toolUsePromptTokenCount")
             if provider == "gemini" else
             ("prompt_tokens", "completion_tokens", "total_tokens", "reasoning_tokens",
              "cached_tokens", "audio_tokens", "image_tokens"))
    result = {name: value[name] for name in names if type(value.get(name)) is int and value[name] >= 0}
    if provider != "gemini":
        for name in ("completion_tokens_details", "prompt_tokens_details"):
            nested = _usage(value.get(name), provider)
            if nested:
                result[name] = nested
        # Only documented numeric billing information, never an arbitrary string.
        if provider == "openrouter" and type(value.get("cost")) in (int, float):
            cost = value["cost"]
            if math.isfinite(cost) and cost >= 0:
                result["cost"] = cost
    return result


def _public_fields(payload: dict, provider: str, result: dict, key: str) -> tuple[str | None, bool]:
    """Return public text and message validity; do not retain hidden fields."""
    if payload.get("error") is not None:
        result["status"] = "provider_error"
        return None, False
    result["returned_model"] = _safe_label(payload.get(PROVIDERS[provider]["model_field"]), key)
    result["returned_model_field"] = PROVIDERS[provider]["model_field"]
    result["usage"] = _usage(payload.get("usageMetadata" if provider == "gemini" else "usage"), provider)
    if provider == "gemini":
        candidates = payload.get("candidates")
        if not candidates:
            feedback = payload.get("promptFeedback")
            result["status"] = ("incomplete_prompt_blocked" if isinstance(feedback, dict)
                                and feedback.get("blockReason") else "incomplete_no_candidates")
            return None, False
        if not isinstance(candidates, list) or len(candidates) != 1:
            raise ValueError
        choice = candidates[0]
        if not isinstance(choice, dict):
            raise ValueError
        finish = choice.get("finishReason")
        result["finish_reason"] = _safe_label(finish, key, max_length=80)
        content = choice.get("content", {})
        if not isinstance(content, dict):
            raise ValueError
        parts = content.get("parts", [])
        if not isinstance(parts, list):
            raise ValueError
        texts, public_parts, valid = [], [], content.get("role") == "model"
        for part_index, part in enumerate(parts):
            if not isinstance(part, dict) or type(part.get("thought", False)) is not bool:
                raise ValueError
            if part.get("thought"):
                continue
            if "text" not in part:
                valid = False  # A tool/media part cannot be silently called complete.
                continue
            if not isinstance(part["text"], str):
                raise ValueError
            encoded = part["text"].encode("utf-8")
            texts.append(part["text"])
            public_parts.append({"part_index": part_index, "bytes": len(encoded), "sha256": sha256(encoded)})
        result["public_text_parts"] = public_parts
        result["termination_complete"] = finish == "STOP"
        result["termination_kind"] = ("length" if finish == "MAX_TOKENS" else
                                      "continuation_required" if finish == "CONTINUATION" else
                                      "stop" if finish == "STOP" else "other_or_missing")
        return "".join(texts) if texts else None, valid
    choices = payload.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        raise ValueError
    choice = choices[0]
    if choice.get("error") is not None or choice.get("finish_reason") == "error":
        result["status"] = "provider_error"
        return None, False
    finish = choice.get("finish_reason")
    result["finish_reason"] = _safe_label(finish, key, max_length=80)
    if provider == "openrouter":
        result["native_finish_reason"] = _safe_label(choice.get("native_finish_reason"), key, max_length=80)
    message = choice.get("message")
    if not isinstance(message, dict):
        raise ValueError
    public = message.get("content")
    if public is not None and not isinstance(public, str):
        raise ValueError
    result["termination_complete"] = finish == "stop"
    result["termination_kind"] = "length" if finish == "length" else "stop" if finish == "stop" else "other_or_missing"
    valid = (message.get("role") == "assistant" and not message.get("tool_calls")
             and not message.get("function_call") and not message.get("refusal"))
    return public, valid


def reasoning_budget_diagnostics(result: Mapping[str, object]) -> dict:
    """Classify safe result metadata only, without modifying it or reading text.

    This OpenRouter-specific inference is not a token recount or proof of cause.
    Preserve provider counters, including an inconsistent negative difference;
    never label their subtraction an exact count of visible tokens.
    """
    status = result.get("http_status")
    if (result.get("provider") != "openrouter" or type(status) is not int
            or not 200 <= status < 300 or result.get("response_body_complete") is not True
            or result.get("status") != "incomplete_length"
            or result.get("termination_kind") != "length"
            or result.get("public_text_nonempty") is not False
            or "public_content" not in result):
        return {}
    content = result["public_content"]
    if content is not None and not (isinstance(content, dict)
            and type(content.get("bytes")) is int and content["bytes"] == 0):
        return {}  # Whitespace is public text, even when public_text_nonempty is false.
    usage = result.get("usage")
    if not isinstance(usage, dict):
        return {}
    details = usage.get("completion_tokens_details")
    if not isinstance(details, dict):
        return {}
    completion, reasoning = usage.get("completion_tokens"), details.get("reasoning_tokens")
    if (type(completion) is not int or type(reasoning) is not int
            or completion < 0 or reasoning < completion or reasoning <= 0):
        return {}
    diagnostic = {
        "code": "possible_reasoning_budget_exhaustion",
        "evidence": "length_with_empty_public_text_and_reported_reasoning_at_least_completion",
        "reported_completion_tokens": completion,
        "reported_reasoning_tokens": reasoning,
        "reasoning_counter_source": "usage.completion_tokens_details.reasoning_tokens",
        "reported_completion_minus_reasoning_tokens": completion - reasoning,
        "reported_token_accounting": ("reasoning_exceeds_completion" if reasoning > completion
                                      else "reasoning_equals_completion"),
        "visible_token_count_inferred": False,
        "causal_conclusion": "not_proven",
    }
    if "reasoning_tokens" in usage:
        top_level = usage["reasoning_tokens"]
        if type(top_level) is int and top_level >= 0 and top_level != reasoning:
            diagnostic["reported_top_level_reasoning_tokens"] = top_level
            diagnostic["reported_reasoning_counter_conflict"] = True
    return diagnostic


def _interpret(response: TransportResponse, provider: str, result: dict, key: str) -> bytes | None:
    result.update(http_status=response.status, response_body_complete=response.body_complete,
                  read_failure_kind=response.read_failure_kind,
                  http_error_body_discarded=response.error_body_discarded,
                  raw_http_body_saved=False, response_headers_saved=False)
    if not 200 <= response.status < 300:
        result["status"] = {401: "http_401_unauthorized", 403: "http_403_forbidden",
                            402: "http_402_payment_required", 429: "http_429_rate_limited"}.get(
            response.status, "redirect_blocked" if 300 <= response.status < 400 else "http_error")
        if response.http_error_projection is not None:
            result["http_error_diagnostics"] = _validated_http_error_projection(
                response.http_error_projection, key)
        return None
    if not response.body_complete:
        result["status"] = "timeout_during_response_body" if response.read_failure_kind == "timeout" else "incomplete_http_body"
        result["outcome_unknown"] = True
        return None
    try:
        payload = json.loads(response.body.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError
        public, valid = _public_fields(payload, provider, result, key)
        if result["status"] in ("provider_error", "incomplete_prompt_blocked", "incomplete_no_candidates"):
            return None
        encoded = public.encode("utf-8") if public is not None else None
        if encoded is not None and _contains_key(encoded, key):
            result.update(status="credential_echo_blocked", public_text_parts=[])
            return None
        if encoded is not None:
            result["public_content"] = {"file": CONTENT_FILE, "hash_file": CONTENT_HASH_FILE,
                                        "bytes": len(encoded), "characters": len(public), "sha256": sha256(encoded)}
        result["public_text_nonempty"] = isinstance(public, str) and bool(public.strip())
        if result["termination_kind"] == "length":
            result["status"] = "incomplete_length"
        elif result["termination_kind"] == "continuation_required":
            result["status"] = "incomplete_continuation_required"
        elif not result["public_text_nonempty"]:
            result["status"] = "incomplete_no_public_content"
        elif not result["termination_complete"] or not valid:
            result["status"] = "incomplete_finish_or_message"
        else:
            result.update(status="complete_response", complete_response=True,
                          live_api_verified=result["provenance"] == "official-api-call")
        result["budget_diagnostics"] = reasoning_budget_diagnostics(result)
        return encoded
    except (ValueError, KeyError, IndexError, TypeError, UnicodeError, RecursionError):
        # No partially interpreted public text is an accepted exact original.
        result.update(status="protocol_error", public_content=None, public_text_parts=[],
                      complete_response=False)
        return None


def _existing_result(directory: Path, plan: dict, provenance: str) -> dict | None:
    result_path = directory / "result.json"
    if not result_path.exists():
        if any((directory / name).exists() for name in
               ("attempt.json", "result.sha256", CONTENT_FILE, CONTENT_HASH_FILE)):
            raise ExternalWriterError("previous_attempt_preserved_no_automatic_retry")
        return None
    try:
        original = result_path.read_bytes()
        if (directory / "result.sha256").read_bytes() != (sha256(original) + "\n").encode("ascii"):
            raise ValueError
        result = json.loads(original)
        attempt = json.loads((directory / "attempt.json").read_bytes())
        for record in (result, attempt):
            if (record["schema"] != SCHEMA or record["request_sha256"] != plan["request_sha256"]
                    or record["attempt_nonce"] != plan["attempt_nonce"]
                    or record["plan_sha256"] != sha256(json_bytes(plan, pretty=True))
                    or record["provenance"] != provenance):
                raise ValueError
        content = result["public_content"]
        if content is None:
            if any((directory / name).exists() for name in (CONTENT_FILE, CONTENT_HASH_FILE)):
                raise ValueError
        else:
            raw = (directory / CONTENT_FILE).read_bytes()
            if (sha256(raw) != content["sha256"] or len(raw) != content["bytes"]
                    or (directory / CONTENT_HASH_FILE).read_bytes() != (content["sha256"] + "\n").encode("ascii")):
                raise ValueError
    except (ValueError, KeyError, TypeError, UnicodeError, OSError):
        raise ExternalWriterError("existing_result_integrity_or_provenance_failure") from None
    return {**result, "reused_existing_result": True, "network_called_this_invocation": False}


def run(prompt: str | Path, output_dir: str | Path, *, provider: str, model: str,
        max_output_tokens: int, send: bool = False, timeout: float = 900.0,
        prompt_sha256: str | None = None, attempt_nonce: str | None = None,
        transport: Transport | None = None, environ: Mapping[str, str] | None = None) -> dict:
    """One frozen plan/attempt; transport injection is offline evidence only."""
    if not isinstance(provider, str) or provider not in PROVIDERS:
        raise ExternalWriterError("unsupported_provider")
    config = PROVIDERS[provider]
    if model != config["model"]:
        raise ExternalWriterError("exact_allowlisted_model_required")
    if type(max_output_tokens) is not int or max_output_tokens <= 0:
        raise ExternalWriterError("positive_explicit_output_token_budget_required")
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 1 <= timeout <= 3600:
        raise ExternalWriterError("timeout_must_be_between_1_and_3600_seconds")
    if type(send) is not bool:
        raise ExternalWriterError("send_must_be_boolean")
    directory, prompt_path = Path(output_dir).absolute(), Path(prompt).resolve()
    if directory.is_symlink():
        raise ExternalWriterError("invalid_output_directory")
    directory = directory.resolve()
    if prompt_path in {directory / name for name in ARTIFACT_NAMES}:
        raise ExternalWriterError("input_and_output_must_be_separate")
    original = prompt_path.read_bytes()
    text = original.decode("utf-8")  # Preserve BOM, CRLF, whitespace and every material.
    if not text.strip():
        raise ExternalWriterError("empty_prompt")
    digest = sha256(original)
    if prompt_sha256 is not None and (not isinstance(prompt_sha256, str)
            or not re.fullmatch(r"[a-fA-F0-9]{64}", prompt_sha256) or prompt_sha256.lower() != digest):
        raise ExternalWriterError("prompt_hash_mismatch")
    binding = {"kind": "snapshot-only"}
    freeze_path = prompt_path.with_suffix(".freeze.json")
    if freeze_path.exists():
        try:
            frozen = freeze_path.read_bytes()
            if json.loads(frozen)["sha256_lf"] != digest:
                raise ValueError
        except (ValueError, KeyError, TypeError, UnicodeError):
            raise ExternalWriterError("frozen_packet_hash_mismatch") from None
        binding = {"kind": "packet-manifest", "manifest_sha256": sha256(frozen)}
    if prompt_sha256 is not None:
        binding["expected_sha256_verified"] = True
    if provider == "gemini":
        payload = {"contents": [{"role": "user", "parts": [{"text": text}]}],
                   "generationConfig": {"maxOutputTokens": max_output_tokens,
                                        "thinkingConfig": {"includeThoughts": False}}}
        budget_field = "generationConfig.maxOutputTokens"
    else:
        payload = {"model": model, "messages": [{"role": "user", "content": text}], "stream": False}
        budget_field = "max_tokens" if provider == "openrouter" else "max_completion_tokens"
        payload[budget_field] = max_output_tokens
        if provider == "openrouter":
            payload["provider"] = {"allow_fallbacks": False, "max_price": {"prompt": 0, "completion": 0, "request": 0}}
            # Visibility only: this does not disable/cap reasoning or reserve public tokens.
            payload["reasoning"] = {"exclude": True}
        else:
            payload["n"] = 1
            payload["include_reasoning"] = False  # GPT-OSS does not support reasoning_format.
    wire, url = json_bytes(payload), config["endpoint"]
    request_digest = sha256(b"POST\n" + url.encode("ascii") + b"\n" + wire)
    key = _load_key(config["key_env"], os.environ if environ is None else environ, send)
    # Check before creating the directory; a dry plan needs no configured key.
    if key is not None and (_contains_key(original, key) or _contains_key(wire, key)):
        raise ExternalWriterError("credential_in_planned_artifact_blocked")
    provenance = "official-api-call" if transport is None else "offline-injected-transport"
    with _locked(directory):
        nonce = _nonce(directory, attempt_nonce)
        plan = {"schema": SCHEMA, "provider": provider, "protocol": config["protocol"],
                "model": model, "method": "POST", "endpoint": url, "api_key_env": config["key_env"],
                "attempt_nonce": nonce, "nonce_scope": "local ledger only; not server idempotency",
                "prompt": {"file": "prompt.utf8.txt", "bytes": len(original), "characters": len(text),
                           "sha256": digest, "freeze_binding": binding},
                "payload_file": "request.json", "payload_bytes": len(wire), "payload_sha256": sha256(wire),
                "request_sha256": request_digest, "output_budget": {budget_field: max_output_tokens},
                "stream": False, "timeout_seconds": timeout,
                "timeout_semantics": "urllib per blocking socket operation; not an overall wall-clock deadline",
                "automatic_retries": 0, "automatic_continuation": False, "redirects_allowed": False,
                "cross_model_fallback": False, "prompt_truncated": False,
                "proxy_policy": "respect ambient user settings; do not modify system settings",
                "billing_guarantee": False, "free_status": "account/provider terms apply; client parameters do not prove billing",
                "returned_model_evidence": "provider label only; not underlying-weight verification", "scope": SCOPE}
        artifacts = {"prompt.utf8.txt": original, "request.json": wire, "plan.json": json_bytes(plan, pretty=True)}
        if key is not None and any(_contains_key(value, key) for value in artifacts.values()):
            raise ExternalWriterError("credential_in_planned_artifact_blocked")
        for name, value in artifacts.items():
            _same_or_absent(directory / name, value)
        for name, value in artifacts.items():
            _write_new(directory / name, value)
        if not send:
            return {"schema": SCHEMA, "status": "dry_run", "provider": provider,
                    "request_sha256": request_digest, "prompt_sha256": digest, "attempt_nonce": nonce,
                    "network_called": False, "previous_attempt_exists": (directory / "attempt.json").exists(), "scope": SCOPE}
        previous = _existing_result(directory, plan, provenance)
        if previous is not None:
            if _contains_key(json_bytes(previous), key):
                raise ExternalWriterError("credential_in_existing_result_blocked")
            return previous
        plan_digest = sha256(artifacts["plan.json"])
        attempt = {"schema": SCHEMA, "attempt_nonce": nonce, "provider": provider,
                   "request_sha256": request_digest, "plan_sha256": plan_digest, "provenance": provenance,
                   "started_at_utc": datetime.now(timezone.utc).isoformat(),
                   "policy": "One transport invocation. Never replay this directory after interruption."}
        _write_new(directory / "attempt.json", json_bytes(attempt, pretty=True))
        result = {"schema": SCHEMA, "provider": provider, "requested_model": model,
                  "returned_model": None, "returned_model_evidence": "provider label only; not weight proof",
                  "request_sha256": request_digest, "prompt_sha256": digest, "plan_sha256": plan_digest,
                  "attempt_nonce": nonce, "provenance": provenance,
                  "live_api_verified": False, "live_api_verification_scope": "complete protocol response only",
                  "transport_calls": 1, "network_called_this_invocation": transport is None,
                  "automatic_retries": 0, "complete_response": False, "termination_complete": False,
                  "termination_kind": None, "finish_reason": None, "public_content": None,
                  "public_text_parts": [], "public_text_nonempty": False,
                  "semantic_acceptance": "not_evaluated", "usage": {}, "budget_diagnostics": {}, "scope": SCOPE,
                  "status": "transport_error", "outcome_unknown": False,
                  "raw_http_body_saved": False, "response_headers_saved": False}
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        headers["x-goog-api-key" if provider == "gemini" else "Authorization"] = key if provider == "gemini" else "Bearer " + key
        raw, started = None, time.monotonic()
        try:
            answer = (official_transport if transport is None else transport)(url, wire, headers, float(timeout))
            if (not isinstance(answer, TransportResponse) or type(answer.status) is not int
                    or not 100 <= answer.status <= 599 or not isinstance(answer.body, bytes)
                    or type(answer.body_complete) is not bool or type(answer.error_body_discarded) is not bool
                    or answer.read_failure_kind not in (None, "timeout", "read_failure", "size_limit")):
                result.update(status="invalid_transport_response", outcome_unknown=True)
            else:
                raw = _interpret(answer, provider, result, key)
        except Exception as error:
            result.update(status="timeout" if _is_timeout(error) else "transport_error", outcome_unknown=True,
                          transport_error_category=_transport_error_category(error))
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        result["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        serialized = json_bytes(result, pretty=True)
        if _contains_key(serialized, key):
            raise ExternalWriterError("credential_in_result_blocked_attempt_preserved")
        if raw is not None:
            _write_new(directory / CONTENT_FILE, raw)
            _write_new(directory / CONTENT_HASH_FILE, (sha256(raw) + "\n").encode("ascii"))
        _write_new(directory / "result.json", serialized)
        _write_new(directory / "result.sha256", (sha256(serialized) + "\n").encode("ascii"))
        return result


class _SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid command line. Use --help; never pass an API key as an argument.\n")


def main(argv: list[str] | None = None) -> int:
    parser = _SafeParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--provider", required=True, choices=tuple(PROVIDERS))
    parser.add_argument("--model", required=True)
    parser.add_argument("--max-output-tokens", type=int, required=True)
    parser.add_argument("--timeout", type=float, default=900.0)
    parser.add_argument("--prompt-sha256")
    parser.add_argument("--attempt-nonce")
    parser.add_argument("--send", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = run(**vars(args))
    except ExternalWriterError as error:
        print(json.dumps({"status": "blocked", "error": error.args[0]}))
        return 2
    except (OSError, ValueError, UnicodeError, RecursionError):
        print(json.dumps({"status": "blocked", "error": "input_or_artifact_error"}))
        return 2
    fields = ("status", "provider", "request_sha256", "prompt_sha256", "attempt_nonce", "provenance",
              "live_api_verified", "complete_response", "termination_complete", "semantic_acceptance",
              "http_status", "reused_existing_result", "outcome_unknown", "transport_error_category")
    print(json.dumps({name: result[name] for name in fields if name in result}, sort_keys=True))
    return 0 if result["status"] in ("dry_run", "complete_response") else 1


if __name__ == "__main__":
    sys.exit(main())
