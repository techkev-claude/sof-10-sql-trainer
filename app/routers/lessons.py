import json
import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException

logger = logging.getLogger("sql-trainer.lessons")

router = APIRouter(prefix="/api/lessons", tags=["lessons"])

LESSONS_DIR = Path(__file__).resolve().parent.parent / "data" / "lessons"

REQUIRED_FIELDS = ("id", "title", "tasks", "demo_db_sql")

_lessons_by_id: dict[str, dict] = {}
_lessons_sorted: list[dict] = []


def load_lessons() -> None:
    """Load and validate all lesson JSON files into memory. Called once at startup."""
    _lessons_by_id.clear()
    _lessons_sorted.clear()

    if not LESSONS_DIR.exists():
        logger.warning("Lessons directory %s existiert nicht.", LESSONS_DIR)
        return

    for path in sorted(LESSONS_DIR.glob("*.json")):
        try:
            with path.open("r", encoding="utf-8") as f:
                lesson = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Lektion %s konnte nicht geladen werden: %s", path.name, exc)
            continue

        missing = [field for field in REQUIRED_FIELDS if field not in lesson]
        if missing:
            logger.warning(
                "Lektion %s fehlen Pflichtfelder %s - wird uebersprungen.", path.name, missing
            )
            continue

        if lesson["id"] in _lessons_by_id:
            logger.warning("Doppelte Lektions-ID %s in %s - wird uebersprungen.", lesson["id"], path.name)
            continue

        _lessons_by_id[lesson["id"]] = lesson
        _lessons_sorted.append(lesson)

    _lessons_sorted.sort(key=lambda l: l.get("order", 999))
    logger.info("%d Lektionen geladen.", len(_lessons_sorted))


def _lesson_summary(lesson: dict) -> dict:
    return {
        "id": lesson["id"],
        "title": lesson["title"],
        "category": lesson.get("category", ""),
        "difficulty": lesson.get("difficulty", "beginner"),
        "order": lesson.get("order", 999),
        "description": lesson.get("description", ""),
        "task_count": len(lesson.get("tasks", [])),
    }


@router.get("")
async def get_lessons():
    return [_lesson_summary(l) for l in _lessons_sorted]


@router.get("/{lesson_id}")
async def get_lesson(lesson_id: str):
    lesson = _lessons_by_id.get(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail=f"Lektion '{lesson_id}' nicht gefunden.")
    return lesson
