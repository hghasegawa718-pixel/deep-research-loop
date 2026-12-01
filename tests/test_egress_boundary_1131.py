import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import research_egress_boundary as m


class FakeResponse:
    status = 200
    def __init__(self, raw): self.raw = raw
    def read(self, n): return self.raw
    def __enter__(self): return self
    def __exit__(self, *a): return False


class FakeOpener:
    def open(self, request, timeout):
        assert request.full_url.startswith('https://')
        assert 'Authorization' not in request.headers
        assert 'Cookie' not in request.headers
        return FakeResponse(b'{"ok":true}')


def test_probe_records_http_and_no_credentials():
    r = m.probe('https://example.invalid/x', 10, FakeOpener())
    assert r['http_status'] == 200 and r['raw'] == b'{"ok":true}'
    assert r['error'] is None


def test_run_writes_sha_and_bounded_result(tmp_path):
    args = type('Args', (), {'case_name': 'unit', 'url': ['https://example.invalid/x'],
                             'output_dir': str(tmp_path), 'timeout': 10})()
    assert m.run(args, FakeOpener()) == 0
    d = (tmp_path/'egress-boundary-result.json').read_text(encoding='utf-8')
    assert 'AUTH' not in d and 'Cookie' not in d
    assert '"complete": false' in d and '"authenticate"' not in d
    assert (tmp_path/'probe-1.bin').read_bytes() == b'{"ok":true}'


def test_url_and_timeout_validation():
    try: m.probe('ftp://example.invalid/x', 10)
    except ValueError as exc: assert 'http_or_https' in str(exc)
    else: raise AssertionError('bad scheme accepted')
