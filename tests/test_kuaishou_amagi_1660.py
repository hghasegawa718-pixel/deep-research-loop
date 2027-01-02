"""Offline behavior checks for the bundled amagi 快手 comment adapter."""
import importlib.util
import json
from pathlib import Path

SCRIPT = _paths.find_script(Path(__file__).resolve().parents[1] / "scripts", "research_kuaishou_amagi_comments.py")


def load():
    spec = importlib.util.spec_from_file_location("ks_amagi", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_manifest(out, roots):
    receipts = []
    payloads = {
        "video.json": {"response": {"success": True, "data": {}}},
        "comments.json": {
            "response": {
                "success": True,
                "data": {
                    "commentCount": 4187,
                    "pcursor": "next",
                    "rootComments": roots,
                    "subCommentsMap": {"r1": {"subComments": [{"comment_id": "c1", "content": "child"}]}},
                },
                "meta": {},
            }
        },
    }
    import hashlib
    for name, payload in payloads.items():
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        (out / name).write_bytes(body)
        receipts.append({"kind": name[:-5], "method": name, "file": name, "bytes": len(body),
                         "sha256": hashlib.sha256(body).hexdigest()})
    (out / "manifest.json").write_text(json.dumps({"receipts": receipts}, ensure_ascii=False), encoding="utf-8")


def test_url_and_bounded_union(tmp_path, monkeypatch):
    module = load()
    assert module.photo_id_from_url("https://www.kuaishou.com/short-video/3x5pf8ia4zc76tc") == "3x5pf8ia4zc76tc"
    assert module.photo_id_from_url("3x5pf8ia4zc76tc") == "3x5pf8ia4zc76tc"

    class Proc:
        stdout = "ok"
        stderr = ""
        returncode = 0

    def fake_run(argv, **kwargs):
        make_manifest(Path(argv[argv.index("--out") + 1]), [
            {"comment_id": 1, "content": "first", "author_name": "a"},
            {"comment_id": 2, "content": "second", "author_name": "b"},
            {"comment_id": 1, "content": "duplicate", "author_name": "a"},
        ])
        return Proc()

    node = tmp_path / "node"
    header = bytearray(256)
    header[:6] = b"\x7fELF\x02\x01"
    header[16:20] = b"\x03\x00\xb7\x00"
    node.write_bytes(bytes(header) + b"/lib/ld-linux-aarch64.so.1\0")
    node.chmod(0o755)
    monkeypatch.setattr(module.shutil, "which",
                        lambda name: str(node) if name == "node" else None)
    monkeypatch.setattr(module.subprocess, "run", fake_run)
    out = tmp_path / "out"
    rc = module.run(type("Args", (), {
        "url": "https://www.kuaishou.com/short-video/3x5pf8ia4zc76tc", "photo_id": None,
        "number": 50, "node": "node", "timeout": 10, "output_dir": str(out),
    })())
    assert rc == 0
    result = json.loads((out / "kuaishou-amagi-result.json").read_text(encoding="utf-8"))
    assert result["roots_returned"] == 2 and result["children_returned"] == 1
    assert result["nodes"] == 3 and result["comment_count_hint"] == 4187
    assert result["complete"] is False and result["cookies_read"] is False
    assert result["captcha_solved"] is False and result["login_required"] is False
    assert len(result["receipts"]) == 2
    assert all(row["sha256"] and row["bytes"] for row in result["receipts"])


def test_rejects_bad_url_and_existing_result(tmp_path):
    module = load()
    try:
        module.photo_id_from_url("https://example.com/video")
    except ValueError as exc:
        assert str(exc) == "kuaishou_photo_id_required"
    else:
        raise AssertionError("bad url accepted")
    out = tmp_path / "out"
    out.mkdir()
    (out / "kuaishou-amagi-result.json").write_text("{}", encoding="utf-8")
    try:
        module.run(type("Args", (), {
            "url": "3x5pf8ia4zc76tc", "photo_id": None, "number": 50,
            "node": "node", "timeout": 10, "output_dir": str(out),
        })())
    except FileExistsError as exc:
        assert str(exc) == "result_exists"
    else:
        raise AssertionError("existing result overwritten")

