import pytest

from app.rendering import render_fragment


def _save(client, content, title=None):
    return client.post("/notes", json={"content": content, "title": title}).json()


def test_renders_full_page(client):
    note = _save(client, "# Groceries\n\n- **milk**\n- eggs\n")
    response = client.get(f"/notes/{note['id']}/html")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "script-src" not in response.headers["content-security-policy"]
    html = response.text
    assert html.startswith("<!DOCTYPE html>")
    assert "<title>Groceries</title>" in html
    assert "<h1>Groceries</h1>" in html
    assert "<li><strong>milk</strong></li>" in html


def test_renders_fragment(client):
    note = _save(client, "Hello *world*")
    response = client.get(f"/notes/{note['id']}/html", params={"fragment": True})
    assert response.text == "<p>Hello <em>world</em></p>\n"


def test_renders_uploaded_note(client):
    files = {"file": ("doc.md", b"## Uploaded\n", "text/markdown")}
    note = client.post("/notes/upload", files=files).json()
    assert "<h2>Uploaded</h2>" in client.get(f"/notes/{note['id']}/html").text


def test_title_is_escaped(client):
    note = _save(client, "body", title="<script>alert(1)</script>")
    html = client.get(f"/notes/{note['id']}/html").text
    assert "<title>&lt;script&gt;alert(1)&lt;/script&gt;</title>" in html
    assert "<script>" not in html


def test_raw_html_and_unsafe_links_are_neutralised():
    html = render_fragment(
        '<script>alert(1)</script>\n\n<img src=x onerror="alert(1)">\n\n[click](javascript:alert(1))'
    )
    assert "<script>" not in html
    assert "<img" not in html
    assert 'href="javascript:' not in html


def test_supports_tables_code_and_strikethrough():
    html = render_fragment("| a | b |\n|---|---|\n| 1 | 2 |\n\n~~old~~\n\n```py\nx = 1\n```\n")
    assert "<table>" in html and "<td>1</td>" in html
    assert "<s>old</s>" in html
    assert '<code class="language-py">x = 1' in html


@pytest.mark.parametrize("note_id", ["0" * 32, "not-an-id", "..%2F..%2Fetc%2Fpasswd", "A" * 32])
def test_unknown_or_malformed_id_is_404(client, note_id):
    assert client.get(f"/notes/{note_id}/html").status_code == 404


def test_missing_markdown_file_is_404(client, store):
    note = _save(client, "# Gone")
    (store.root / note["filename"]).unlink()
    assert client.get(f"/notes/{note['id']}/html").status_code == 404
