"""NVIDIA NIM adapter for the existing PaperOrchestra content contract."""
import base64
import os
import threading
import time

import fitz
from dotenv import load_dotenv
from openai import OpenAI, APIStatusError

load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))
DEFAULT_MODEL = "nvidia/nemotron-3-super-120b-a12b"
DEFAULT_VISION_MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"
BASE_URL = "https://integrate.api.nvidia.com/v1"
_client = None
_lock = threading.Lock()


def is_nvidia_model(model_name):
    return model_name.startswith("nvidia/")


def get_nvidia_client():
    global _client
    if _client is None:
        with _lock:
            if _client is None:
                key = os.getenv("NVIDIA_API_KEY", "").strip()
                if not key:
                    raise ValueError("Set NVIDIA_API_KEY in the environment or .env file.")
                _client = OpenAI(api_key=key, base_url=BASE_URL, timeout=180, max_retries=2)
    return _client


def convert_contents(contents):
    """Translate Gemini text/image/PDF parts without sending raw PDF to NIM."""
    if isinstance(contents, str):
        contents = [contents]
    result = []
    for part in contents:
        if isinstance(part, str):
            result.append({"type": "text", "text": part})
            continue
        if getattr(part, "text", None) is not None:
            result.append({"type": "text", "text": part.text})
            continue
        inline = getattr(part, "inline_data", None)
        if inline is None or inline.data is None:
            raise ValueError("Unsupported NVIDIA content part.")
        mime = inline.mime_type or ""
        if mime == "application/pdf":
            with fitz.open(stream=inline.data, filetype="pdf") as doc:
                pdf_text = "\n\n".join(page.get_text() for page in doc)
            if not pdf_text.strip():
                raise ValueError("PDF has no extractable text. Supply OCR text or page images.")
            result.append({"type": "text", "text": "Extracted PDF text:\n" + pdf_text})
        elif mime.startswith("image/"):
            data = base64.b64encode(inline.data).decode("ascii")
            result.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}})
        else:
            raise ValueError(f"Unsupported NVIDIA attachment type: {mime}")
    if not result:
        raise ValueError("No content supplied.")
    return result


def call_nvidia_with_contents(contents, model_name, result_parsing_func,
                              generation_configs=None, check_parsed_response_not_none=True,
                              max_retries=3, base_interval_sec=2):
    config = dict(generation_configs or {})
    system = config.pop("system_instruction", None)
    if config.pop("tools", None):
        raise ValueError("Gemini native tools cannot be sent to NVIDIA NIM.")
    allowed = {"temperature", "top_p", "max_tokens", "max_output_tokens"}
    unsupported = set(config) - allowed
    if unsupported:
        raise ValueError(f"Unsupported NVIDIA generation settings: {sorted(unsupported)}")
    max_tokens = int(config.pop("max_output_tokens", config.pop("max_tokens", os.getenv("NVIDIA_MAX_TOKENS", "16384"))))
    if max_tokens < 1:
        raise ValueError("NVIDIA_MAX_TOKENS must be positive.")
    content = convert_contents(contents)
    has_images = any(part["type"] == "image_url" for part in content)
    if model_name == DEFAULT_MODEL:
        model_name = os.getenv("NVIDIA_TEXT_MODEL", DEFAULT_MODEL)
    if has_images:
        model_name = os.getenv("NVIDIA_VISION_MODEL", DEFAULT_VISION_MODEL)
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    user_content = content if has_images else "\n\n".join(part["text"] for part in content)
    messages.append({"role": "user", "content": user_content})
    client = get_nvidia_client()
    for attempt in range(max(1, min(max_retries, 3))):
        try:
            response = client.chat.completions.create(
                model=model_name, messages=messages, max_tokens=max_tokens,
                stream=False, **config
            )
            choice = response.choices[0]
            if choice.finish_reason == "length":
                raise ValueError("NVIDIA output token limit reached; increase NVIDIA_MAX_TOKENS or reduce task size.")
            raw = choice.message.content
            if not isinstance(raw, str) or not raw.strip():
                raise ValueError("NVIDIA returned no final text.")
            parsed = result_parsing_func(raw)
            if parsed is None and check_parsed_response_not_none:
                raise ValueError("NVIDIA response could not be parsed.")
            return {"raw_response": raw, "parsed_response": parsed}
        except APIStatusError as exc:
            # The SDK handles transient HTTP failures. Do not multiply its retries.
            raise RuntimeError(f"NVIDIA API request failed (HTTP {exc.status_code}).") from None
        except ValueError as exc:
            if "token limit" in str(exc) or attempt + 1 >= max(1, min(max_retries, 3)):
                raise
            time.sleep(min(base_interval_sec * (2 ** attempt), 10))
