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
| M0 | Define research direction, logic layers, and per-layer claims |
| M1 | Create materials directory structure (`./素材箱/`) |
| M2 | Organize PDFs/docs into aspect folders |
| M2.5 | Auto-extract paper metadata (title, authors, year, DOI) |
| M3 | Generate Obsidian vault skeleton |
| M4 | Screen abstracts → extract evidence → score evidence strength |
| M5 | Generate per-layer assessment reports + full synthesis report |
| M6 | Build Obsidian Canvas knowledge graphs |

---

## API Keys

| Key | Required | Purpose |
|-----|----------|---------|
| `DEEPSEEK_API_KEY` | **Yes** | M0–M4 LLM calls (screening, extraction) |
| `ANTHROPIC_API_KEY` | **Yes** | M5 report generation — the pipeline will fail at M5 without this |

> **Note:** M5 uses Anthropic exclusively for higher-quality reasoning. It is the most expensive step.
> All other modules use DeepSeek only and never touch the Anthropic key.

---

## Configuration

Edit `config.yaml` to change:
- LLM models (`workhorse` for screening, `reasoning` for extraction, `m5_report` for Anthropic reports)
- Obsidian vault path (`paths.vault`)
- Git auto-commit toggle
