import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
import fitz
from utils import nvidia_utils as nim


class NvidiaAdapterTests(unittest.TestCase):
    def test_text_and_image_conversion(self):
        items = nim.convert_contents(["hello", NS(text=None, inline_data=NS(data=b"img", mime_type="image/png"))])
        self.assertEqual(items[0], {"type": "text", "text": "hello"})
        self.assertEqual(items[1]["image_url"]["url"], "data:image/png;base64,aW1n")

    def test_pdf_conversion(self):
        with fitz.open() as doc:
            doc.new_page().insert_text((50, 50), "Test paper")
            data = doc.tobytes()
        items = nim.convert_contents([NS(text=None, inline_data=NS(data=data, mime_type="application/pdf"))])
        self.assertIn("Test paper", items[0]["text"])

    @patch("utils.nvidia_utils.get_nvidia_client")
    def test_text_request(self, client):
        create = client.return_value.chat.completions.create
        create.return_value = NS(choices=[NS(finish_reason="stop", message=NS(content="ok"))])
        with patch.dict("os.environ", {"NVIDIA_TEXT_MODEL": nim.DEFAULT_MODEL}):
            response = nim.call_nvidia_with_contents(["hi"], nim.DEFAULT_MODEL, str.upper,
                {"system_instruction": "system", "temperature": 0.1, "max_tokens": 20})
        self.assertEqual(response["parsed_response"], "OK")
        self.assertEqual(create.call_args.kwargs["model"], nim.DEFAULT_MODEL)
        self.assertEqual(create.call_args.kwargs["messages"], [
            {"role": "system", "content": "system"}, {"role": "user", "content": "hi"}])

    @patch("utils.nvidia_utils.get_nvidia_client")
    def test_vision_routing(self, client):
        create = client.return_value.chat.completions.create
        create.return_value = NS(choices=[NS(finish_reason="stop", message=NS(content="ok"))])
        with patch.dict("os.environ", {"NVIDIA_VISION_MODEL": nim.DEFAULT_VISION_MODEL}):
            nim.call_nvidia_with_contents([NS(text=None, inline_data=NS(data=b"img", mime_type="image/png"))],
                nim.DEFAULT_MODEL, str, {"max_tokens": 20})
        self.assertEqual(create.call_args.kwargs["model"], nim.DEFAULT_VISION_MODEL)

    def test_reject_native_tools(self):
        with self.assertRaises(ValueError):
            nim.call_nvidia_with_contents(["hi"], nim.DEFAULT_MODEL, str, {"tools": [object()]})

    @patch("utils.nvidia_utils.get_nvidia_client")
    def test_truncated_response(self, client):
        client.return_value.chat.completions.create.return_value = NS(
            choices=[NS(finish_reason="length", message=NS(content="partial"))])
        with self.assertRaisesRegex(ValueError, "token limit"):
            nim.call_nvidia_with_contents(["hi"], nim.DEFAULT_MODEL, str)

if __name__ == "__main__":
    unittest.main()
