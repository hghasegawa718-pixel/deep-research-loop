"""DRL entrypoint must run runtime preflight before business commands."""
from contextlib import redirect_stdout
from io import StringIO
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from agent_wholly_reach import doctor


def load_drl():
    spec = importlib.util.spec_from_file_location('drl_workflow_gate_test', ROOT / 'scripts/drl.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call(module, args):
    out = StringIO()
    with redirect_stdout(out):
        code = module.main(args)
    return code, json.loads(out.getvalue())


FAIL = {'ok': False, 'failed': [{'name': 'ffmpeg', 'fetch_latest': 'https://example.invalid/ffmpeg'}], 'hint': 'Run awr.py doctor'}


def test_drl_business_command_blocked_before_spawn(monkeypatch):
    monkeypatch.delenv('AWR_PREFLIGHT_SELFTEST', raising=False)
    module = load_drl()
    monkeypatch.setattr(doctor, 'preflight', lambda: FAIL)
    code, data = call(module, ['calc'])
    assert code == 2 and data['error'] == 'PREFLIGHT_REQUIRED'
    assert data['executed'] is False and data['network_called'] is False
    assert data['preflight']['failed'][0]['name'] == 'ffmpeg'
    assert code == 2


def test_drl_preflight_command_reports_failure_and_version_allowed(monkeypatch):
    module = load_drl()
    monkeypatch.setattr(doctor, 'preflight', lambda: FAIL)
    code, data = call(module, ['preflight'])
    assert code == 2 and data['failed'][0]['name'] == 'ffmpeg'
    code, data = call(module, ['version'])
    assert code == 0 and data['version']
