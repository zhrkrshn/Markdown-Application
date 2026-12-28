"""File-based note storage.

Each note is stored as two files in the notes directory:
  <id>.md    the Markdown content, exactly as submitted
  <id>.json  its metadata (see NoteMeta)
"""

import logging
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from pydantic import ValidationError

from app.models import NoteMeta

logger = logging.getLogger(__name__)

_NOTE_ID = re.compile(r"[0-9a-f]{32}")
_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", re.MULTILINE)


def derive_title(content: str, fallback: str = "Untitled") -> str:
    """Use the first Markdown ATX heading as the title, else the fallback."""
    match = _HEADING.search(content)
    return match.group(1).strip()[:200] if match else fallback


class NoteStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def save(self, content: str, title: str | None = None) -> NoteMeta:
        self.root.mkdir(parents=True, exist_ok=True)
        note_id = uuid.uuid4().hex
        meta = NoteMeta(
            id=note_id,
            title=(title or "").strip() or derive_title(content),
            filename=f"{note_id}.md",
            created_at=datetime.now(timezone.utc),
            size_bytes=len(content.encode("utf-8")),
        )
        (self.root / meta.filename).write_text(content, encoding="utf-8")
        (self.root / f"{note_id}.json").write_text(meta.model_dump_json(), encoding="utf-8")
        return meta

    def list_all(self) -> list[NoteMeta]:
        """All saved notes, newest first. Unreadable or orphaned entries are skipped."""
        if not self.root.is_dir():
            return []
        notes = []
        for path in self.root.glob("*.json"):
            try:
                meta = NoteMeta.model_validate_json(path.read_text(encoding="utf-8"))
            except (OSError, ValidationError) as exc:
                logger.warning("Skipping unreadable note metadata %s: %s", path.name, exc)
                continue
            if (self.root / meta.filename).is_file():
                notes.append(meta)
        return sorted(notes, key=lambda n: n.created_at, reverse=True)

    def get(self, note_id: str) -> tuple[NoteMeta, str] | None:
        """A note's metadata and Markdown content, or None if there is no such note."""
        # Ids are uuid4 hex; checking the shape also keeps lookups inside root.
        if not _NOTE_ID.fullmatch(note_id):
            return None
        try:
            meta = NoteMeta.model_validate_json(
                (self.root / f"{note_id}.json").read_text(encoding="utf-8")
            )
            content = (self.root / meta.filename).read_text(encoding="utf-8")
        except (OSError, ValidationError):
            return None
        return meta, content
