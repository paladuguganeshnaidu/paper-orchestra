"""Explicit opt-in live NVIDIA test; never prints credentials."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.nvidia_utils import DEFAULT_MODEL, call_nvidia_with_contents

if __name__ == "__main__":
    result = call_nvidia_with_contents(
        ["Reply with the word OK."], DEFAULT_MODEL, str.strip,
        generation_configs={"max_tokens": 2048}, max_retries=1,
    )
    print("NVIDIA text response:", result["parsed_response"])
