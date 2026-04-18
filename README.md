# Research Feasibility Pipeline V3

A multi-step research feasibility assessment pipeline built with Streamlit. Given a research direction, the pipeline screens literature, extracts evidence, and generates a structured feasibility report.

## Requirements

- Python 3.9+
- A [DeepSeek API key](https://platform.deepseek.com/)

## Setup

```bash
# 1. Clone the repository
git clone https://github.com/your-username/your-repo-name.git
cd your-repo-name

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure API keys
cp .env.example .env
# Open .env and fill in your API keys

# 4. Start the app
streamlit run app.py
```

The app will open at `http://localhost:8501`.

## Pipeline Modules

| Module | Purpose |
|--------|---------|
| M0 | Set literature search criteria |
| M1 | Generate feasibility logic chain |
| M2 | Literature search across databases |
| M3 | PDF download |
| M4 | Evidence extraction |
| M5 | Feasibility assessment |
| M6 | Report generation |

## Configuration

Edit `config.yaml` to change:
- LLM provider and model (`workhorse` / `reasoning`)
- Obsidian vault path
- Search database settings
- Deduplication threshold

## API Keys

| Key | Required | Purpose |
|-----|----------|---------|
| `DEEPSEEK_API_KEY` | Yes | All LLM calls |
| `ANTHROPIC_API_KEY` | No | Only if switching to Anthropic models |
| `SEMANTIC_SCHOLAR_API_KEY` | No | Higher rate limits for Semantic Scholar |
