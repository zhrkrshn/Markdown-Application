import json
from datetime import datetime, timedelta, timezone


def _save(client, content):
    return client.post("/notes", json={"content": content}).json()


def test_empty_when_no_notes(client):
    response = client.get("/notes")
    assert response.status_code == 200
    assert response.json() == {"total": 0, "limit": 50, "offset": 0, "notes": []}


def test_lists_text_and_uploaded_notes(client):
    first = _save(client, "# First")
    files = {"file": ("second.md", b"# Second", "text/markdown")}
    second = client.post("/notes/upload", files=files).json()

    body = client.get("/notes").json()
    assert body["total"] == 2
    assert sorted(body["notes"], key=lambda n: n["id"]) == sorted([first, second], key=lambda n: n["id"])


def test_orders_by_created_at(client, store):
    older = _save(client, "# Older")
    newer = _save(client, "# Newer")
    # Make "older" genuinely newer on disk, to prove ordering uses created_at.
    path = store.root / f"{older['id']}.json"
    meta = json.loads(path.read_text())
    meta["created_at"] = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    path.write_text(json.dumps(meta))

    ids = [n["id"] for n in client.get("/notes").json()["notes"]]
    assert ids == [older["id"], newer["id"]]


def test_pagination(client):
    for i in range(5):
        _save(client, f"# Note {i}")
    newest_first = [n["id"] for n in client.get("/notes").json()["notes"]]

    page = client.get("/notes", params={"limit": 2, "offset": 1}).json()
    assert page["total"] == 5
    assert (page["limit"], page["offset"]) == (2, 1)
    assert [n["id"] for n in page["notes"]] == newest_first[1:3]

    assert client.get("/notes", params={"offset": 10}).json()["notes"] == []


def test_rejects_bad_paging_params(client):
    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
        assert client.get("/notes", params=params).status_code == 422


def test_skips_corrupt_and_orphaned_entries(client, store):
    good = _save(client, "# Good")
    orphan = _save(client, "# Orphan")
    (store.root / orphan["filename"]).unlink()
    (store.root / "broken.json").write_text("{not json")

    body = client.get("/notes").json()
    assert body["total"] == 1
    assert body["notes"][0]["id"] == good["id"]
