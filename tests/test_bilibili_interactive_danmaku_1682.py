"""Offline checks for decoded Bilibili interactive danmaku payloads."""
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


class InteractiveDanmaku1682(unittest.TestCase):
    def test_vote_payload_is_readable(self):
        payload = ('{"vote_id":14421466,"question":"is it true","cnt":2629,'
                   '"options":[{"idx":1,"desc":"yes","cnt":1023,"has_self_def":false},'
                   '{"idx":2,"desc":"no","cnt":1303,"has_self_def":false}]}').encode()
        command = (varint_field(1, 7) + varint_field(2, 28221639909)
                   + bytes_field(4, b"#VOTE#") + bytes_field(5, "vote title".encode())
                   + varint_field(6, 172331) + bytes_field(9, payload))
        got = m.parse(varint_field(8, 2000) + bytes_field(9, command))
        row = got["command_danmaku"][0]
        self.assertEqual(row["command_type"], "#VOTE#")
        self.assertEqual(row["title"], "vote title")
        self.assertEqual(row["position_ms"], 172331)
        self.assertEqual(row["payload"]["vote_id"], 14421466)
        self.assertEqual(row["payload"]["question"], "is it true")
        self.assertEqual(row["payload"]["options"][1]["cnt"], 1303)
        self.assertFalse(row["payload_parse_error"])
        self.assertEqual(row["field_9"], payload.decode())
        self.assertFalse(got["complete"])

    def test_grade_payload_and_expression_text(self):
        payload = '{"grade_id":4454297,"msg":"grade now","count":1719,"avg_score":8.4}'.encode()
        command = (bytes_field(4, b"#GRADE#") + bytes_field(5, "grade".encode())
                   + bytes_field(9, payload))
        variant = (bytes_field(1, "front".encode())
                   + bytes_field(2, b"https://i0.hdslb.com/bfs/a.png?auth_key=SECRET"))
        expression = bytes_field(1, variant)
        got = m.parse(bytes_field(9, command) + bytes_field(12, expression))
        row = got["command_danmaku"][0]
        self.assertEqual(row["payload"]["avg_score"], 8.4)
        self.assertEqual(row["payload"]["grade_id"], 4454297)
        item = got["expressions"][0]
        self.assertEqual(item["texts"], ["front"])
        self.assertEqual(item["icon"], "https://i0.hdslb.com/bfs/a.png")
        self.assertEqual(item["variants"][0]["texts"], ["front"])

    def test_bad_json_is_recorded_not_fabricated(self):
        command = bytes_field(4, b"#VOTE#") + bytes_field(9, b"not-json")
        got = m.parse(bytes_field(9, command))
        self.assertTrue(got["command_danmaku"][0]["payload_parse_error"])
        self.assertEqual(got["command_danmaku"][0]["payload"], {})


if __name__ == "__main__":
    unittest.main()
