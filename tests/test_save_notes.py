import json

from app.config import settings
from app.storage import derive_title


def test_save_markdown_text(client, store):
    body = "# Shopping list\n\n- milk\n- eggs\n"
    response = client.post("/notes", json={"content": body})

    assert response.status_code == 201
    meta = response.json()
    assert meta["title"] == "Shopping list"
    assert meta["size_bytes"] == len(body.encode())
    assert (store.root / meta["filename"]).read_text() == body
    assert json.loads((store.root / f"{meta['id']}.json").read_text())["id"] == meta["id"]


def test_explicit_title_wins(client):
    response = client.post("/notes", json={"content": "# Heading", "title": "My title"})
    assert response.json()["title"] == "My title"


def test_untitled_when_no_heading(client):
    response = client.post("/notes", json={"content": "just text"})
    assert response.json()["title"] == "Untitled"


def test_each_save_gets_unique_id(client):
    a = client.post("/notes", json={"content": "same"}).json()
    b = client.post("/notes", json={"content": "same"}).json()
    assert a["id"] != b["id"]


def test_rejects_empty_content(client):
    assert client.post("/notes", json={"content": ""}).status_code == 422
    assert client.post("/notes", json={"content": "   \n"}).status_code == 422
    assert client.post("/notes", json={}).status_code == 422


def test_rejects_oversized_text(client, monkeypatch):
    monkeypatch.setattr(settings, "max_note_bytes", 10)
    assert client.post("/notes", json={"content": "x" * 11}).status_code == 413


def test_upload_markdown_file(client, store):
    body = "Some notes without a heading\n"
    response = client.post(
        "/notes/upload", files={"file": ("meeting-notes.md", body.encode(), "text/markdown")}
    )

    assert response.status_code == 201
    meta = response.json()
    assert meta["title"] == "meeting-notes"
    assert (store.root / meta["filename"]).read_text() == body


def test_upload_uses_heading_and_form_title(client):
    files = {"file": ("a.markdown", b"# From heading\n", "text/markdown")}
    assert client.post("/notes/upload", files=files).json()["title"] == "From heading"
    files = {"file": ("a.md", b"# From heading\n", "text/markdown")}
    response = client.post("/notes/upload", files=files, data={"title": "Form title"})
    assert response.json()["title"] == "Form title"


def test_upload_rejects_wrong_extension(client):
    files = {"file": ("notes.txt", b"hello", "text/plain")}
    assert client.post("/notes/upload", files=files).status_code == 415


def test_upload_rejects_non_utf8(client):
    files = {"file": ("bad.md", b"\xff\xfe\x00bad", "text/markdown")}
    assert client.post("/notes/upload", files=files).status_code == 422


def test_upload_rejects_empty_and_oversized(client, monkeypatch):
    assert client.post("/notes/upload", files={"file": ("e.md", b"", "text/markdown")}).status_code == 422
    monkeypatch.setattr(settings, "max_note_bytes", 10)
    files = {"file": ("big.md", b"x" * 11, "text/markdown")}
    assert client.post("/notes/upload", files=files).status_code == 413


def test_derive_title():
    assert derive_title("intro\n\n## Second level ##\n") == "Second level"
    assert derive_title("#not a heading") == "Untitled"
