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
| `MDAPP_MAX_NOTE_BYTES` | `1000000` | Largest note accepted, in bytes |

## API
### `POST /notes` — save Markdown text
```bash
curl -X POST localhost:8000/notes \
  -H 'content-type: application/json' \
  -d '{"content": "# Groceries\n\n- milk", "title": "optional"}'
```

### `POST /notes/upload` — save an uploaded `.md` / `.markdown` file
```bash
curl -F file=@notes.md -F title=optional localhost:8000/notes/upload
```

Both return `201` with the note's metadata:
```json
{"id": "9f0a…", "title": "Groceries", "filename": "9f0a….md",
 "created_at": "2026-12-28T00:21:50Z", "size_bytes": 20}
```
If no title is given, it is taken from the first Markdown heading, then the uploaded
file's name, then `Untitled`. Errors: `413` too large, `415` not a Markdown file,
`422` empty or not UTF-8.

### `GET /notes` — list saved notes
Newest first, paged with `limit` (1–100, default 50) and `offset` (default 0).
```bash
curl 'localhost:8000/notes?limit=20&offset=0'
```
```json
{"total": 2, "limit": 20, "offset": 0,
 "notes": [{"id": "6c59…", "title": "Hello", "filename": "6c59….md",
            "created_at": "2026-12-28T00:21:50Z", "size_bytes": 15}, …]}
```

### `GET /notes/{id}/html` — render a note as HTML
Returns a standalone HTML page (`text/html`) titled with the note's title. Add
`?fragment=true` to get only the rendered body, for embedding.
```bash
curl localhost:8000/notes/6c59…/html
curl 'localhost:8000/notes/6c59…/html?fragment=true'
# <h1>Hello</h1>
# <p>World</p>
```
Rendering follows CommonMark plus tables and strikethrough. Raw HTML in a note is
shown as text rather than run, `javascript:` links are not linked, and pages are
served with a Content-Security-Policy that allows no scripts. Unknown ids return `404`.

Each note is stored as `<id>.md` (content as submitted) plus `<id>.json` (metadata).

## Project layout
```
app/
  main.py        # FastAPI app and router registration
  config.py      # Settings
  models.py      # Request/response schemas
  storage.py     # File-based note storage
  rendering.py   # Markdown to HTML
  dependencies.py
  routers/       # One module per feature area
tests/           # pytest suite
```

## Roadmap
Work is delivered in phases, each on its own `zhrkrshn/<feature-name>` branch off `main`.

- [x] **Phase 1 – Project setup:** scaffolding, health check, test harness
- [x] **Phase 2 – Save notes:** `POST /notes` accepting Markdown text (and file upload)
- [x] **Phase 3 – List notes:** `GET /notes`
- [x] **Phase 4 – Render notes:** `GET /notes/{id}/html` returns the rendered HTML
- [ ] **Phase 5 – Grammar check:** `POST /grammar` returns grammar issues for a note
