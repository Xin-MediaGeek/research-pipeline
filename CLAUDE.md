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
- `DEEPSEEK_API_KEY` — required for M0–M4 LLM calls (workhorse + reasoning models)
- `ANTHROPIC_API_KEY` — required for M5 report generation (uses `claude-sonnet-4-6` by default)

## Architecture

This is a **multi-step research feasibility pipeline** built with Streamlit. `app.py` is a single-page app that routes to module renderers based on sidebar navigation. All modules are fully implemented.

### Pipeline Modules (M0–M6)

Modules are sequential — each reads the previous module's checkpoint and gates on completion before rendering. The sidebar shows live status badges (🟢 completed, 🟡 draft, ⚪ pending).

| Module | File | Checkpoint | Purpose |
|--------|------|------------|---------|
| M0 | `modules/m0_scope.py` | `m0_scope.json` | Define research direction, logical layers, and per-layer aspects/claims |
| M1 | `modules/m1_materials_box.py` | `m1_materials_box.json` | Create directory structure under `./素材箱/` mirroring the scope hierarchy |
| M2 | `modules/m2_placement.py` | `m2_placement.json` | Organize PDFs/docs into aspect folders; reference global library |
| M2.5 | `modules/m2_5_metadata.py` | `m2_5_metadata.json` | Auto-extract paper metadata (title, authors, year, DOI) with manual correction UI |
| M3 | `modules/m3_vault.py` | `m3_vault.json` | Generate Obsidian vault skeleton — layer notes and blank material notes |
| M4 | `modules/m4_evidence.py` | `m4_evidence.json` | Screen abstracts → extract full-text evidence → human scores evidence strength (1–6) |
| M5 | `modules/m5_reports.py` | `m5_reports.json` | Generate per-layer logical assessment reports + full synthesis report via LLM |
| M6 | `modules/m6_knowledge_graph.py` | `m6_canvas.json` | Build Obsidian Canvas visualizations linking aspects to supporting papers |

### Checkpoint System (`utils/checkpoint.py`)

State is persisted as JSON under `checkpoints/`. Each file has the shape:
```json
{ "status": "pending|draft|confirmed|completed|in_progress|rolled_back", "timestamp": "...", "payload": {} }
```

`rollback_checkpoint()` archives the file before overwriting.

### LLM Abstraction (`utils/api_clients.py`)

`call_llm(config_key, prompt, system_prompt)` dispatches to the provider and model specified under `models.<config_key>` in `config.yaml`. Three keys are defined:

| Key | Provider | Used by | Purpose |
|-----|----------|---------|---------|
| `workhorse` | DeepSeek | M4 | High-frequency tasks (abstract screening) |
| `reasoning` | DeepSeek | M4 | Core reasoning (evidence extraction) |
| `m5_report` | Anthropic | M5 only | Report generation — do not use in other modules |

Retry logic: 3 attempts with 2-second backoff. To switch a model, update `provider` and `model` in `config.yaml`.

### Evidence Matrix (`checkpoints/m4_evidence_matrix.json`)

M4 produces a 2D structure `matrix[paper_id][layer_id]` containing:
```python
{
  "screening": "yes|no|maybe",
  "extraction": { "aspects": [...], "error": null },
  "human_corrections": { "层1-A": 5, ... }
}
```
Each aspect entry in `extraction.aspects` contains `aspect_id`, `support_judgment`, `initial_strength_score`, and `key_finding`.

### Obsidian Integration

- `utils/obsidian_writer.py` — writes layer notes, paper notes, and report docs to `vault/`
- `utils/canvas_generator.py` — generates `.canvas` JSON files for M6 knowledge graph
- Vault path is configured under `paths.vault` in `config.yaml` (default: `./vault`)

### Prompt Templates

Stored as `.txt` files under `prompts/`, using Python `str.format()` with named placeholders:

| File | Used by | Placeholders |
|------|---------|--------------|
| `abstract_screening.txt` | M4 | `{abstract}`, `{layers_json}` |
| `evidence_extraction.txt` | M4 | `{doc_text}`, `{layer_id}`, `{layer_name}`, `{aspects_json}` |
| `layer_report.txt` | M5 | `{layer_doc_content}`, `{evidence_context}` |
| `full_report.txt` | M5 | `{research_direction}`, `{layer_summaries}` |

LLM responses for M4 are expected to be raw JSON; `_parse_json()` strips markdown code fences before parsing.

## Adding a New Module

1. Create `modules/mN_<name>.py` with a `render_mN()` function
2. Add a tuple to the `MODULES` list in `app.py`: `("Label", "checkpoint_filename.json", ["completed"])`
3. Add a routing branch in `app.py`
4. At the top of `render_mN()`, load the prior module's checkpoint and gate on its completion status
