# Research Feasibility Pipeline V3

A multi-step research feasibility assessment pipeline built with Streamlit. Given a research direction, the pipeline screens literature, extracts evidence, and generates a structured feasibility report.

[中文说明 README_zh.md](README_zh.md)

---

## Requirements

- Python 3.9+
- A [DeepSeek API key](https://platform.deepseek.com/) (free tier available)

---

## Quick Start (Download ZIP)

If you are not familiar with Git, you can download and run the app without installing Git.

**Step 1 — Download the project**

Click the green **Code** button on this page → **Download ZIP** → unzip to a folder of your choice.

**Step 2 — Install Python**

Download and install Python 3.9 or later from [python.org](https://www.python.org/downloads/).
During installation, check **"Add Python to PATH"**.

**Step 3 — Open a terminal in the project folder**

On Windows: open the unzipped folder, click the address bar, type `cmd`, and press Enter.

**Step 4 — Install dependencies**

```bash
pip install -r requirements.txt
```

**Step 5 — Configure your API key**

In the project folder, find `.env.example`. Make a copy of it, rename the copy to `.env`, then open it with Notepad and fill in your DeepSeek API key:

```
DEEPSEEK_API_KEY=your_key_here
```

**Step 6 — Start the app**

```bash
streamlit run app.py
```

The app will open automatically in your browser at `http://localhost:8501`.

---

## Setup via Git (for developers)

```bash
git clone https://github.com/Xin-MediaGeek/research-pipeline.git
cd research-pipeline
pip install -r requirements.txt
cp .env.example .env   # then fill in your API keys
streamlit run app.py
```

---

## Pipeline Modules

| Module | Purpose |
|--------|---------|
| M0 | Set literature search criteria |
| M1 | Generate feasibility logic chain |
| M2 | Literature search across databases |
| M3 | PDF download |
| M4 | Evidence extraction |
| M5 | Feasibility assessment |
| M6 | Report & knowledge graph generation |

---

## API Keys

| Key | Required | Purpose |
|-----|----------|---------|
| `DEEPSEEK_API_KEY` | Yes | All LLM calls |
| `ANTHROPIC_API_KEY` | No | Only if switching to Anthropic models in `config.yaml` |
| `SEMANTIC_SCHOLAR_API_KEY` | No | Higher rate limits for Semantic Scholar |

---

## Configuration

Edit `config.yaml` to change:
- LLM provider and model (`workhorse` / `reasoning`)
- Obsidian vault path
- Search database settings
- Deduplication threshold
