import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "frontend"))
import personal_runtime as runtime

class PersonalRuntimeTests(unittest.TestCase):
    def test_key_validation(self):
        with patch.object(runtime, "OpenAI") as cls:
            client = cls.return_value.__enter__.return_value
            client.chat.completions.create.return_value.choices[0].message.content = "OK"
            self.assertTrue(runtime.validate_key("test-key"))
            self.assertEqual(cls.call_args.kwargs["api_key"], "test-key")
    def test_safe_names(self):
        self.assertEqual(runtime.safe_figure_name("../../graph.png"), "graph.png")
        with self.assertRaises(ValueError):
            runtime.safe_figure_name("script.py")
    def test_launch_isolates_key(self):
        with patch.object(runtime.subprocess, "Popen") as popen:
            folder, process = runtime.launch("idea", "real log", [], "test-key", runtime.MODEL, "cvpr2025")
            try:
                args, kwargs = popen.call_args
                self.assertNotIn("test-key", args[0])
                self.assertEqual(kwargs["env"]["NVIDIA_API_KEY"], "test-key")
                self.assertEqual((Path(folder.name)/"raw_materials/idea_sparse.md").read_text(), "idea")
            finally:
                folder.cleanup()
    def test_result_and_redaction(self):
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder)
            (run/"pipeline.log").write_text("secret")
            self.assertEqual(runtime.read_log(run, ["secret"]), "[REDACTED]")
            self.assertFalse(runtime.result_ready(run, 0))
            (run/"final_paper.pdf").write_bytes(b"PDF")
            self.assertTrue(runtime.result_ready(run, 0))
            self.assertFalse(runtime.result_ready(run, 1))
