# Helix - AI Research Assistant

Helix is an AI-powered research assistant that plans, executes, and summarizes research on a given topic using local LLMs (via Ollama) and arXiv for sourcing papers.

## Features

- **Automated Research Planning**: Breaks down a research question into subtopics.
- **ArXiv Integration**: Fetches real research papers from arXiv.
- **Local LLM Processing**: Uses Ollama (default: `qwen3:4b`) to analyze and synthesize information.
- **Structured Output**: Generates a research plan, notes per subtopic, and a final summary.

## Prerequisites

1.  **Python 3.8+**
2.  **Ollama**: Installed and running locally.
    - Download from [ollama.com](https://ollama.com/)
    - Pull the default model: `ollama pull qwen3:4b` (or configure a different model in `config.py`)

## Installation

Clone the repository and install dependencies:

```bash
git clone <repository_url>
cd helix
pip install -r requirements.txt
```

## Usage

1.  Ensure Ollama is running (`ollama serve`).
2.  Run the main script:

```bash
python main.py
```

3.  Enter your research question when prompted.

## Configuration

You can configure the Ollama URL and model in `config.py` or via environment variables:

-   `OLLAMA_BASE_URL`: Defaults to `http://localhost:11434/api/generate`
-   `OLLAMA_MODEL`: Defaults to `qwen3:4b`

## license

[MIT](LICENSE)
