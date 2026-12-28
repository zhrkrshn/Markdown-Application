import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_store
from app.main import app
from app.storage import NoteStore


@pytest.fixture
def store(tmp_path) -> NoteStore:
    return NoteStore(tmp_path / "notes")


@pytest.fixture
def client(store) -> TestClient:
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()
