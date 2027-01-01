"""Offline checks for the bundled Agent Reach Jina endpoint patch."""
import base64
import hashlib
import sys
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_agent_reach_setup as setup  # noqa: E402

WHEEL = (HERE.parent / "assets/agent-reach/wheels"
         / "agent_reach-1.6.1-py3-none-any.whl")
MEMBER = "agent_reach/channels/web.py"


class AgentReachJina1669(unittest.TestCase):
    def test_bundled_web_channel_prefers_mirror(self):
        with zipfile.ZipFile(WHEEL) as archive:
            source = archive.read(MEMBER).decode("utf-8")
            record = archive.read("agent_reach-1.6.1.dist-info/RECORD").decode("utf-8")
        self.assertIn("https://r.jinaai.cn/", source)
        self.assertIn("https://r.jina.ai/", source)
        self.assertLess(source.index("https://r.jinaai.cn/"),
                        source.index("https://r.jina.ai/"))
        self.assertIn("urllib.error.HTTPError", source)
        expected = base64.urlsafe_b64encode(hashlib.sha256(source.encode()).digest())
        expected = expected.rstrip(b"=").decode("ascii")
        self.assertIn(f"{MEMBER},sha256={expected},{len(source.encode())}", record)

    def test_checksum_manifest_tracks_patched_wheel(self):
        digest = hashlib.sha256(WHEEL.read_bytes()).hexdigest()
        sums = (HERE.parent / "assets/agent-reach/SHA256SUMS").read_text(encoding="utf-8")
        self.assertIn(f"{digest}  wheels/agent_reach-1.6.1-py3-none-any.whl", sums)

    def test_installer_checks_patch(self):
        source = (_paths.find_script(Path(__file__).resolve().parents[1] / "scripts",
                          "research_agent_reach_setup.py")).read_text(encoding="utf-8")
        self.assertIn("def installed_agent_reach_patch", source)
        self.assertIn("jina_patch_reinstall_failed", source)
        self.assertIn('AGENT_REACH_VERSION = "1.6.3"', source)


if __name__ == "__main__":
    unittest.main()
