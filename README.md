# Markdown-Application
A simple note-taking app that lets users upload markdown files, check the grammar, save the note, and render it in HTML.

## Stack
- Python 3.11+ with [FastAPI](https://fastapi.tiangolo.com/)
- pytest for tests

## Getting started
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```
Interactive API docs are served at `http://127.0.0.1:8000/docs`.

Run the tests:
```bash
pytest
```

## Configuration
| Variable | Default | Purpose |
|---|---|---|
| `MDAPP_NOTES_DIR` | `data/notes` | Where saved notes are stored |

## Project layout
```
app/
  main.py        # FastAPI app and router registration
  config.py      # Settings
  routers/       # One module per feature area
tests/           # pytest suite
```

## Roadmap
Work is delivered in phases, each on its own `zhrkrshn/<feature-name>` branch off `main`.

- [x] **Phase 1 – Project setup:** scaffolding, health check, test harness
- [ ] **Phase 2 – Save notes:** `POST /notes` accepting Markdown text (and file upload)
- [ ] **Phase 3 – List notes:** `GET /notes`
- [ ] **Phase 4 – Render notes:** `GET /notes/{id}/html` returns the rendered HTML
- [ ] **Phase 5 – Grammar check:** `POST /grammar` returns grammar issues for a note
