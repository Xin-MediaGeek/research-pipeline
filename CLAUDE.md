# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the App

```bash
# Install dependencies
pip install -r requirements.txt

# Start the Streamlit app
streamlit run app.py
```

The app runs on `http://localhost:8501` by default.

## Environment Variables

Populate `.env` with:
- `DEEPSEEK_API_KEY` — required for all LLM calls (default provider)
- `ANTHROPIC_API_KEY` — only needed if switching a model to `provider: anthropic` in `config.yaml`
- `SEMANTIC_SCHOLAR_API_KEY` — optional; increases Semantic Scholar rate limits

## Architecture

This is a **multi-step research feasibility pipeline** built with Streamlit. `app.py` is a single-page app that routes to module renderers based on sidebar navigation. Only M0 and M1 are implemented; M2–M6 render a placeholder stub.

### Pipeline Modules (M0–M6)

Modules are sequential — each reads the previous module's checkpoint and gates on `status == "completed"` before rendering.

| Module | File | Purpose |
|--------|------|---------|
| M0 | `modules/m0_criteria.py` | Set literature search criteria (year range, language, doc types) |
| M1 | `modules/m1_logic_chain.py` | Generate a feasibility/necessity logic chain via LLM |
| M2–M6 | (not yet built) | Literature search, PDF download, evidence extraction, assessment, report |

### Checkpoint System (`utils/checkpoint.py`)

State is persisted as JSON under `checkpoints/`. Each file has the shape:
```json
{ "status": "pending|draft|completed|rolled_back", "timestamp": "...", "payload": {} }
```

M1 uses two checkpoints: `m1_draft.json` (intermediate editable state) and `m1_logic_chain.json` (confirmed output). `rollback_checkpoint()` archives the file before overwriting.

### LLM Abstraction (`utils/api_clients.py`)

`call_llm(config_key, prompt, system_prompt)` dispatches to the provider and model specified under `models.<config_key>` in `config.yaml`. Two keys are defined:
- `workhorse` — high-frequency tasks (screening, extraction)
- `reasoning` — core reasoning (logic chain, assessment, report)

Both currently point to DeepSeek via the OpenAI-compatible API. To use Anthropic, set `provider: anthropic` and update the model ID in `config.yaml`.

### Academic Database Search (`utils/api_clients.py`)

`search_semantic_scholar`, `search_pubmed`, and `search_eric` each return a normalized list of `{title, authors, year, doi, abstract, source, paperId}` dicts. IEEE Xplore is configured but disabled (`enabled: false` in `config.yaml`).

### Deduplication (`utils/dedup.py`)

`deduplicate(papers)` first deduplicates by exact DOI match, then by title similarity via `difflib.SequenceMatcher`. The threshold is `dedup.title_similarity_threshold` in `config.yaml` (default 0.9).

### Obsidian Integration (`utils/obsidian_writer.py`)

On M1 confirmation, the logic chain is written as a Markdown note to `vault/逻辑链/<research_direction>.md`. The vault path is set under `paths.vault` in `config.yaml`.

### Prompt Templates

Stored as `.txt` files under `prompts/`, using Python `str.format()` with named placeholders. LLM responses are expected to be raw JSON; `_parse_llm_json()` in M1 strips any markdown code fences before parsing.

## Adding a New Module

1. Create `modules/mN_<name>.py` with a `render_mN()` function
2. Add its checkpoint filename to the `MODULES` list in `app.py`
3. Add a routing branch in `app.py`
4. At the top of `render_mN()`, load the prior module's checkpoint and gate on `status == "completed"`
