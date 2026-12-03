"""Private, bring-your-own-key PaperOrchestra workspace."""
import hmac
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path

import streamlit as st
from openai import APIStatusError
from personal_runtime import MODEL, VISION, ROOT, validate_key, launch, read_log, result_ready

st.set_page_config(page_title="PaperOrchestra | Personal Workspace", page_icon="📄", layout="wide")

password = os.getenv("APP_ACCESS_PASSWORD", "")
if os.getenv("RENDER") and not password:
    st.error("Private deployment is not configured. Set APP_ACCESS_PASSWORD on the server.")
    st.stop()
if password and not st.session_state.get("authenticated"):
    st.title("PaperOrchestra")
    with st.form("login", clear_on_submit=True):
        entered = st.text_input("Workspace password", type="password")
        if st.form_submit_button("Unlock workspace"):
            if hmac.compare_digest(entered.encode(), password.encode()):
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Incorrect workspace password.")
    st.stop()

s = st.session_state
st.title("PaperOrchestra")
st.caption("Personal research workspace · NVIDIA NIM · Bring your own key")
running = s.get("process") is not None and s.process.poll() is None

with st.sidebar:
    st.header("1 · Connect NVIDIA")
    with st.form("connect", clear_on_submit=True):
        key = st.text_input("NVIDIA API key", type="password", disabled=running,
                            placeholder="nvapi-…")
        model = st.selectbox("Writing model", [MODEL, VISION], disabled=running)
        scholar = st.text_input("Semantic Scholar key (optional)", type="password", disabled=running)
        connect = st.form_submit_button("Initialize API", disabled=running)
    if connect:
        s.pop("credential", None)
        s.pop("scholar", None)
        s.pop("model", None)
        try:
            with st.spinner("Validating NVIDIA connection…"):
                validate_key(key, model)
            s.credential, s.model, s.scholar = key.strip(), model, scholar.strip()
        except APIStatusError as exc:
            st.error(f"NVIDIA rejected the request (HTTP {exc.status_code}). Check your key, model access and quota.")
        except Exception:
            st.error("NVIDIA connection failed. Check your key, network and model availability.")
    if s.get("credential"):
        st.success("NVIDIA connected")
        st.caption(s.model)
    else:
        st.info("Initialize your API to enable writing.")
    st.caption("Keys remain in this server session and are not written to disk.")
    if st.button("Disconnect API", disabled=running):
        for k in ("credential", "model", "scholar"):
            s.pop(k, None)
        st.rerun()
    st.link_button("Get NVIDIA API key", "https://build.nvidia.com/")
    st.divider()
    st.header("2 · Paper settings")
    template = st.selectbox("Conference template", ["cvpr2025", "iclr2025"], disabled=running)
    st.caption("Upload existing figures; automatic figure generation is disabled in this NVIDIA-only workspace.")
    if st.button("Clear previous run", disabled=running or not s.get("folder")):
        s.folder.cleanup()
        for k in ("folder", "process", "started", "cancelled"):
            s.pop(k, None)
        st.rerun()

left, right = st.columns([3, 2])
with left:
    st.subheader("Research inputs")
    if st.button("Load built-in CVPR example", disabled=running):
        example = json.loads((ROOT / "frontend/examples/cvpr_example.json").read_text(encoding="utf-8"))
        s.idea = example.get("idea", "")
        s.log = example.get("log", "")
        s.example_figure = example.get("figure_path")
        st.rerun()
    idea = st.text_area("Research idea", key="idea", height=220, disabled=running,
                        placeholder="Problem, proposed approach, novelty and research goals…")
    log = st.text_area("Experimental log", key="log", height=220, disabled=running,
                       placeholder="Actual methods, datasets, results, limitations and observations…")
    uploads = st.file_uploader("Figures (optional)", type=["png", "jpg", "jpeg", "pdf"],
                               accept_multiple_files=True, disabled=running)
    include_example = st.checkbox("Include built-in example figure", value=True, disabled=running) if s.get("example_figure") else False
    if st.button("Begin Writing", type="primary",
                 disabled=running or not s.get("credential") or not idea.strip() or not log.strip()):
        figures = [(f.name, f.getvalue()) for f in uploads]
        if include_example:
            path = ROOT / "frontend/examples" / Path(s.example_figure).name
            if path.is_file() and path.name not in [name for name, _ in figures]:
                figures.append((path.name, path.read_bytes()))
        try:
            folder, process = launch(idea, log, figures, s.credential, s.model, template, s.get("scholar", ""))
            if s.get("folder"):
                s.folder.cleanup()
            s.folder, s.process, s.started, s.cancelled = folder, process, time.monotonic(), False
            st.rerun()
        except Exception as exc:
            st.error("Could not start paper generation. Check inputs and server dependencies.")
    st.caption("Use real experimental data. Review the generated claims and citations before submission.")

with right:
    st.subheader("Writing progress")
    @st.fragment(run_every=2)
    def show_progress():
        if not s.get("folder") or not s.get("process"):
            st.info("Your outline, literature review, writing and refinement progress will appear here.")
            return
        run = Path(s.folder.name)
        process = s.process
        status = process.poll()
        if status is None and time.monotonic() - s.started > 7200:
            process.kill()
            s.cancelled = True
            status = process.wait(timeout=10)
        if status is None:
            st.info("Writing in progress")
            if st.button("Cancel generation"):
                process.terminate()
                s.cancelled = True
                st.rerun()
        elif s.get("cancelled"):
            st.warning("Generation cancelled or exceeded the two-hour limit.")
        elif result_ready(run, status):
            st.success("Paper generated")
            st.download_button("Download final PDF", (run / "final_paper.pdf").read_bytes(),
                               file_name="final_paper.pdf", mime="application/pdf")
            source = run / "latex_writeup"
            if source.is_dir():
                archive = io.BytesIO()
                final_tex = run / "content_refinement_workdir/final_refined_paper.tex"
                allowed = {".tex", ".bib", ".sty", ".bst", ".cls", ".png", ".jpg", ".jpeg", ".pdf"}
                with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
                    for file in source.rglob("*"):
                        if file.is_file() and not file.is_symlink() and file.suffix.lower() in allowed:
                            z.write(file, file.relative_to(source))
                    if final_tex.is_file():
                        z.writestr("main.tex", final_tex.read_text(encoding="utf-8"))
                st.download_button("Download LaTeX source", archive.getvalue(),
                                   file_name="latex_source.zip", mime="application/zip")
        else:
            st.error("Pipeline ended without a final PDF. Check logs for the failing stage.")
        text = read_log(run, (s.get("credential"), s.get("scholar")))
        st.code(text or "Starting pipeline…", language=None)
        if status is not None and s.get("last_finished") != str(run):
            s.last_finished = str(run)
            st.rerun()
    show_progress()
