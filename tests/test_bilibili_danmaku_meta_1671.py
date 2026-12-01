"""Offline checks for anonymous B站 danmaku metadata parsing."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import research_bilibili_danmaku_meta as m  # noqa: E402


def vi(value: int) -> bytes:
    out = bytearray()
    while value > 0x7f:
        out.append((value & 0x7f) | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def varint_field(number: int, value: int) -> bytes:
    return vi((number << 3) | 0) + vi(value)


def bytes_field(number: int, value: bytes) -> bytes:
    return vi((number << 3) | 2) + vi(len(value)) + value


class BilibiliDanmakuMeta1671(unittest.TestCase):
    def test_parse_count_special_and_commands(self):
        command = (varint_field(1, 7) + varint_field(2, 137649199)
                   + bytes_field(4, b"#LINK#") + bytes_field(5, "hello".encode()))
        raw = (varint_field(8, 2000)
               + bytes_field(6, b"https://i0.hdslb.com/bfs/dm/a.bin?auth_key=SECRET")
               + bytes_field(9, command))
        got = m.parse(raw)
        self.assertEqual(got["count_hint"], 2000)
        self.assertEqual(got["special_danmaku_urls"],
                         ["https://i0.hdslb.com/bfs/dm/a.bin"])
        self.assertEqual(got["command_danmaku"][0]["field_5"], "hello")
        self.assertFalse(got["complete"])

    def test_varint_rejects_truncation(self):
        with self.assertRaises(ValueError):
            m.varint(b"\x80", 0)


if __name__ == "__main__":
    unittest.main()
