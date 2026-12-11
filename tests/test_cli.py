import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluate import main, read_jsonl


class HarnessIntegrationTests(unittest.TestCase):
    def test_resume_and_report_only_do_not_repeat_requests(self):
        with tempfile.TemporaryDirectory() as temporary, contextlib.redirect_stdout(io.StringIO()):
            directory = Path(temporary) / "run"
            argv = ["--mock", "--ids", "c001", "--out", str(directory)]
            self.assertEqual(main(argv), 0)
            original = (directory / "baseline.jsonl").read_bytes()
            with patch("pulse.provider.Client.complete", side_effect=AssertionError("Request repeated")):
                self.assertEqual(main(argv + ["--resume"]), 0)
                self.assertEqual(main(argv + ["--report-only"]), 0)
            self.assertEqual((directory / "baseline.jsonl").read_bytes(), original)
            summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["successful_paired_ids"], ["c001"])

    def test_changed_sample_cannot_mix_runs(self):
        with tempfile.TemporaryDirectory() as temporary, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            argv = ["--mock", "--ids", "c001", "--out", temporary]
            self.assertEqual(main(argv), 0)
            with self.assertRaises(SystemExit) as error:
                main(["--mock", "--ids", "c002", "--out", temporary, "--resume"])
            self.assertEqual(error.exception.code, 2)

    def test_reuses_recorded_baseline_with_provenance(self):
        with tempfile.TemporaryDirectory() as temporary, contextlib.redirect_stdout(io.StringIO()):
            previous, current = Path(temporary) / "previous", Path(temporary) / "current"
            self.assertEqual(main(["--mock", "--ids", "c001", "--out", str(previous)]), 0)
            self.assertEqual(main(["--mock", "--ids", "c001", "--out", str(current), "--recorded-baseline", str(previous)]), 0)
            copied = read_jsonl(current / "baseline.jsonl")
            self.assertEqual(len(copied), 1)
            self.assertIn("reused_from", copied[0])
            self.assertEqual(copied[0]["steps"], read_jsonl(previous / "baseline.jsonl")[0]["steps"])

    def test_baseline_only_resume_ignores_unused_solution_change_but_not_provider(self):
        with tempfile.TemporaryDirectory() as temporary, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            argv = ["--mock", "--engine", "baseline", "--ids", "c001", "--out", temporary]
            self.assertEqual(main(argv), 0)
            path = Path(temporary) / "manifest.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["configuration"]["files"]["pulse/engine.py"] = "unused-earlier-solution"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(main(argv + ["--resume"]), 0)
            self.assertTrue((Path(temporary) / "baseline_resume_provenance.jsonl").exists())
            manifest["configuration"]["files"]["pulse/provider.py"] = "different-provider-code"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(SystemExit):
                main(argv + ["--resume"])


if __name__ == "__main__":
    unittest.main()
