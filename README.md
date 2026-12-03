# <div align="center">🎻 PaperOrchestra: A Multi-Agent Framework for Automated AI Research Paper Writing</div>
<div align="center">
  <a href="https://github.com/paladuguganeshnaidu/paper-orchestra">https://github.com/paladuguganeshnaidu/paper-orchestra</a>
</div>
<br><br>

PaperOrchestra is a multi-agent framework for automated AI research paper writing. It flexibly transforms unconstrained pre-writing materials (ideas and experimental logs) into submission-ready LaTeX manuscripts, including comprehensive literature synthesis and generated visuals, such as plots and conceptual diagrams.

Acting like an orchestrated team of specialized agents, it handles outline generation, literature review, section writing, content refinement, and plotting to close the gap between raw research materials and submission ready papers.

<div align="center">
  <img src="assets/overview.png" alt="PaperOrchestra Overview" width="90%"/>
</div>

## Key Features

- **Multi-Agent Pipeline**: Orchestrates specialized agents (Outline, Literature Review, Section Writing, Content Refinement, Plotting) for end-to-end paper generation.
- **Comprehensive Literature Synthesis**: Automatically searches, prioritizes, and integrates relevant literature into the manuscript.
- **Visuals Generation**: Generates plots and supports the inclusion of conceptual diagrams.
- **LaTeX Automation**: Produces submission-ready LaTeX manuscripts adhering to target conference templates.

## Personal workspace (recommended)

The new browser interface accepts your NVIDIA API key directly, validates it, and runs the existing manuscript pipeline. No email or .env file is required. Enter actual research materials or load the sample, then download PDF and LaTeX results.

Local (Python and LaTeX installed): `python -m streamlit run frontend/personal_app.py --server.address=127.0.0.1`.

Docker: `docker build -t paper-orchestra-personal .`, then `docker run --rm -p 127.0.0.1:8501:8501 paper-orchestra-personal`.

For hosting, the included Render blueprint uses a free Docker service. Set a strong private `APP_ACCESS_PASSWORD` in the Render dashboard before using it. The key is held in the server session and passed to the child process only; never commit it. Free hosting memory limits and restarts may interrupt lengthy paper generation. Results are temporary; download promptly. The workspace is designed for one trusted user, not public multi-tenant use. NVIDIA key validation does not guarantee all model endpoints, quotas, or final manuscript success.

## Installation

1.  **Clone & Environment Setup**: Clone the repository and set up a Conda environment named `paper_orchestra` with Python 3.11, then install the required dependencies.
    ```bash
    git clone https://github.com/paladuguganeshnaidu/paper-orchestra.git
    cd paper-orchestra
    conda create -n paper_orchestra python=3.11
    conda activate paper_orchestra
    pip install -r requirements.txt
    ```

2.  **Environment Variables**: Create a `.env` file in the root of the project and add your API keys:
    ```env
    # Add keys if you have them, otherwise leave them empty
    # You need to specify related keys if you want to use the model
    # For example, if you want to use Gemini models, you need to specify either VERTEX_AI_PROJECT and VERTEX_AI_LOCATION, or GEMINI_API_KEY
    # If you want to use OpenAI models, you need to specify OPENAI_API_KEY
    
    NVIDIA_API_KEY=your_nvidia_api_key
    SEMANTIC_SCHOLAR_API_KEY=your_semantic_scholar_api_key
    OPENAI_API_KEY=your_openai_api_key
    VERTEX_AI_PROJECT=your_vertex_ai_project
    VERTEX_AI_LOCATION=your_vertex_ai_location
    GEMINI_API_KEY=your_gemini_api_key

    # if you want to run demo and send emails to yourself at the end, set these 2 fields as well
    SMTP_EMAIL=your_email
    SMTP_PASSWORD=your_password
    ```

## NVIDIA NIM (default)

Copy `.env.example` to `.env` and set `NVIDIA_API_KEY` from [NVIDIA Build](https://build.nvidia.com/).
The default writer is `nvidia/nemotron-3-super-120b-a12b`; image inputs use `nvidia/nemotron-3.5-super-vl-120b-a12b`.
NVIDIA uses an OpenAI-compatible endpoint, but no OpenAI API key is required.
PDF inputs are converted to extracted text; scanned PDFs require OCR or page images.
Literature discovery uses Semantic Scholar relevance search and retrieved metadata, not simulated Google Search.
The Semantic Scholar key is optional but recommended for rate limits. Review citations manually.
NVIDIA free endpoints have usage limits and may change; availability is not guaranteed.
The optional figure-generation workflow still uses Gemini for generated diagrams; leave it disabled for NVIDIA-only operation.
Existing Gemini model selections remain available.

Run a credential-free adapter test: `python -m unittest discover -s tests`.
Run a live text smoke test: `python scripts/nvidia_smoke.py`.

## Dataset

The dataset used for paper generation is **not included** in this code repository. It will be released separately at a later date.
Once available, you should download the dataset and place it under the `datasets/` directory.

## Usage

You can run the paper generation pipeline using the provided bash script or directly via the Python CLI.

### Using the Bash Script
```bash
./paper_writing_cli.sh
```

### Using the Python CLI directly
```bash
python paper_writing_cli.py \
  --raw_materials_dir /path_to_your_raw_materials/ \
  --latex_template_dir /path_to_your_latex_template/ \
  --output_dir /path_to_your_output_folder/ \
  --use_plotting false
```

### Key Arguments
*   `--raw_materials_dir`: (Required) Directory containing the raw materials (e.g., idea and experimental log).
*   `--latex_template_dir`: (Required) Directory containing the LaTeX template (e.g., `templates/cvpr2025`).
*   `--output_dir`: Directory to output the generated paper. If not specified, an automatic folder with a timestamp is created.
*   `--use_plotting`: Enable the plotting agent workflow to generate figures from code (Default: `False`).
*   `--writer_model_name`: LLM for writer and literature agents.
*   `--reflection_model_name`: LLM for reflection agents.

### Interactive Demo

We provide an interactive Streamlit demo for the paper generation pipeline. For instructions on how to run and use it, please refer to the [README.md](frontend/README.md) in the `frontend` directory.

## Project Structure

*   `autoraters/`: Contains scripts for automated evaluation.
*   `methods/`: Core logic for agents and pipeline execution.
*   `templates/`: LaTeX templates for target conferences, you can add your own template by creating a new subfolder under this directory.
*   `utils/`: Utility functions for API calls, PDF handling, etc.

## Citation

If you find this repository helpful, please cite it as follows:

```bibtex
@software{paperorchestra2026,
  title={PaperOrchestra: A Multi-Agent Framework for Automated AI Research Paper Writing},
  author={paladuguganeshnaidu},
  url={https://github.com/paladuguganeshnaidu/paper-orchestra},
  year={2026}
}
```
