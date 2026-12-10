import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from subtitle_toolkit import load
from subtitle_toolkit.cli import _time, main

SAMPLE = Path(__file__).resolve().parent.parent / "examples" / "sample_zh.srt"


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(list(args))
        return code, buf.getvalue()

    def test_time_parsing(self):
        self.assertEqual(_time("1500"), 1500)
        self.assertEqual(_time("-0:02.5"), -2500)
        self.assertEqual(_time("00:01:02,500"), 62_500)

    def test_convert_and_clean(self):
        with tempfile.TemporaryDirectory() as d:
            vtt = Path(d) / "out.vtt"
            self.assertEqual(self.run_cli("convert", str(SAMPLE), str(vtt))[0], 0)
            self.assertTrue(vtt.read_text(encoding="utf-8").startswith("WEBVTT"))

            cleaned = Path(d) / "clean.srt"
            self.run_cli("clean", str(SAMPLE), str(cleaned))
            track = load(cleaned)
            self.assertEqual(len(track), 4)                 # empty cue removed
            self.assertEqual(track[0].text, "欢迎来到数据中心安全培训")

    def test_qa_json_exit_code(self):
        code, out = self.run_cli("qa", str(SAMPLE), "--json")
        self.assertEqual(code, 1)                           # sample has issues on purpose
        data = json.loads(out)
        self.assertEqual(data["total_cues"], 5)
        self.assertIn("overlap", {i["check"] for i in data["issues"]})

    def test_missing_file(self):
        self.assertEqual(self.run_cli("qa", "nope.srt")[0], 2)


if __name__ == "__main__":
    unittest.main()
