"""Launch the unchanged writer with the selected locally configured credential.

Normal writer CLI arguments are supported. --provider PROVIDER --check-config
checks local availability and syntax only; it sends nothing and creates no files.
Credentials are read only for --send or --check-config. A process environment
entry wins, including an empty/invalid entry. Only if it is absent on Windows is
the exact selected variable read from HKCU\\Environment; no values are enumerated
or expanded. Credentials are passed directly to writer.run, never as CLI values,
persisted configuration, or a modification of the process environment.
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
import json
import os
import sys
from typing import Mapping

import research_external_writer as writer


SAFE_RESULT_FIELDS = (
    "status", "provider", "request_sha256", "prompt_sha256", "attempt_nonce", "provenance",
    "live_api_verified", "complete_response", "termination_complete", "semantic_acceptance",
    "http_status", "reused_existing_result", "outcome_unknown",
)


def configured_environment(provider: str, *, read_credentials: bool,
                           environ: Mapping[str, str] | None = None,
                           platform_name: str | None = None,
                           registry_module=None) -> dict[str, str]:
    """Return at most the selected variable, without copying/enumerating environs.

    Optional environment/platform/registry dependencies support isolated tests.
    REG_EXPAND_SZ is accepted as a literal string; it is never expanded.
    """
    if provider not in writer.PROVIDERS:
        raise writer.ExternalWriterError("unsupported_provider")
    if not read_credentials:
        return {}
    name = writer.PROVIDERS[provider]["key_env"]
    environment = os.environ if environ is None else environ
    if name in environment:
        return {name: environment[name]}
    if (os.name if platform_name is None else platform_name) != "nt":
        return {}
    try:
        if registry_module is None:
            import winreg as registry_module
        with registry_module.OpenKey(registry_module.HKEY_CURRENT_USER, "Environment", 0,
                                     registry_module.KEY_READ) as environment_key:
            value, value_type = registry_module.QueryValueEx(environment_key, name)
    except (ImportError, OSError):
        return {}  # Only the writer's static missing-configuration error is exposed.
    if (value_type not in (registry_module.REG_SZ, registry_module.REG_EXPAND_SZ)
            or not isinstance(value, str)):
        raise writer.ExternalWriterError("invalid_user_api_key_environment_value")
    return {name: value}


def main(argv: list[str] | None = None, *, environ: Mapping[str, str] | None = None,
         platform_name: str | None = None, registry_module=None) -> int:
    parser = writer._SafeParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prompt")
    parser.add_argument("--output-dir")
    parser.add_argument("--provider", required=True, choices=tuple(writer.PROVIDERS))
    parser.add_argument("--model")
    parser.add_argument("--max-output-tokens", type=int)
    parser.add_argument("--timeout", type=float, default=900.0)
    parser.add_argument("--prompt-sha256")
    parser.add_argument("--attempt-nonce")
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--send", action="store_true")
    operation.add_argument("--check-config", action="store_true")
    args = parser.parse_args(argv)
    if not args.check_config and any(getattr(args, field) is None for field in
            ("prompt", "output_dir", "model", "max_output_tokens")):
        parser.error("missing_required_writer_arguments")
    try:
        selected = configured_environment(args.provider,
            read_credentials=args.send or args.check_config, environ=environ,
            platform_name=platform_name, registry_module=registry_module)
        if args.check_config:
            writer._load_key(writer.PROVIDERS[args.provider]["key_env"], selected, required=True)
            print(json.dumps({"status": "configuration_available", "provider": args.provider}, sort_keys=True))
            return 0
        options = vars(args).copy()
        del options["check_config"]
        result = writer.run(**options, environ=selected)
    except writer.ExternalWriterError as error:
        print(json.dumps({"status": "blocked", "error": error.args[0]}))
        return 2
    except (OSError, ValueError, UnicodeError, RecursionError):
        print(json.dumps({"status": "blocked", "error": "input_or_artifact_error"}))
        return 2
    print(json.dumps({name: result[name] for name in SAFE_RESULT_FIELDS if name in result}, sort_keys=True))
    return 0 if result["status"] in ("dry_run", "complete_response") else 1


if __name__ == "__main__":
    sys.exit(main())
