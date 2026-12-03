"""Session-scoped launcher for the existing paper pipeline."""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
MODEL = "nvidia/nemotron-3-super-120b-a12b"
VISION = "nvidia/nemotron-3.5-super-vl-120b-a12b"
BASE_URL = "https://integrate.api.nvidia.com/v1"

def validate_key(key, model=MODEL):
    if not key.strip():
        raise ValueError("Enter your NVIDIA API key.")
    with OpenAI(api_key=key.strip(), base_url=BASE_URL, timeout=60, max_retries=0) as client:
        result = client.chat.completions.create(
            model=model, messages=[{"role": "user", "content": "Reply with OK."}],
            max_tokens=1024, stream=False,
        )
        if not result.choices or not result.choices[0].message.content:
            raise ValueError("Model returned no final text.")
    return True

def safe_figure_name(name):
    name = Path(name.replace("\\", "/")).name
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,150}\.(png|jpe?g|pdf)", name, re.I):
        raise ValueError("Use simple filenames for PNG, JPEG or PDF figures.")
    return name

def launch(idea, log, figures, key, model, template, scholar_key=""):
    if not idea.strip() or not log.strip() or not key.strip():
        raise ValueError("Research idea, experimental log, and NVIDIA key are required.")
    if template not in ("cvpr2025", "iclr2025") or model not in (MODEL, VISION):
        raise ValueError("Invalid model or template.")
    checked = [(safe_figure_name(name), data) for name, data in figures]
    if len({n.lower() for n, _ in checked}) != len(checked):
        raise ValueError("Duplicate figure filenames.")
    folder = tempfile.TemporaryDirectory(prefix="paper-orchestra-")
    run = Path(folder.name)
    raw = run / "raw_materials"
    (raw / "figures").mkdir(parents=True)
    (raw / "idea_sparse.md").write_text(idea, encoding="utf-8")
    (raw / "experimental_log.md").write_text(log, encoding="utf-8")
    for name, data in checked:
        (raw / "figures" / name).write_bytes(data)
    env = dict(os.environ)
    # Credentials go only to the child, not the global process or command line.
    for name in ("NVIDIA_API_KEY", "SEMANTIC_SCHOLAR_API_KEY", "GEMINI_API_KEY",
                 "OPENAI_API_KEY", "SMTP_PASSWORD", "APP_ACCESS_PASSWORD"):
        env.pop(name, None)
    env.update(NVIDIA_API_KEY=key.strip(), SEMANTIC_SCHOLAR_API_KEY=scholar_key.strip(),
               NVIDIA_TEXT_MODEL=model, NVIDIA_VISION_MODEL=VISION, PYTHONUNBUFFERED="1",
               PYTHONIOENCODING="utf-8")
    cmd = [sys.executable, "-u", str(ROOT / "paper_writing_cli.py"),
           "--raw_materials_dir", str(raw), "--output_dir", str(run),
           "--latex_template_dir", str(ROOT / "templates" / template),
           "--writer_model_name", model, "--reflection_model_name", model,
           "--use_plotting", "false"]
    try:
        with (run / "pipeline.log").open("wb") as out:
            process = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT)
    except Exception:
        folder.cleanup()
        raise
    return folder, process

def read_log(run, secrets=()):
    path = Path(run) / "pipeline.log"
    if not path.exists():
        return ""
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 60000))
        value = stream.read().decode("utf-8", errors="replace")
    for secret in secrets:
        if secret:
            value = value.replace(secret, "[REDACTED]")
    return value

def result_ready(run, returncode):
    path = Path(run) / "final_paper.pdf"
    return returncode == 0 and path.is_file() and path.stat().st_size > 0
