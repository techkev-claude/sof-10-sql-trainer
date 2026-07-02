from pathlib import Path

import aiosqlite
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/progress", tags=["progress"])

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "progress.db"


class ProgressIn(BaseModel):
    lesson_id: str
    task_id: str = "_lesson_"
    used_solution: bool = False


async def init_progress_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS task_progress (
                lesson_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                attempts INTEGER DEFAULT 1,
                used_solution INTEGER DEFAULT 0,
                PRIMARY KEY (lesson_id, task_id)
            );
            """
        )
        await db.commit()


@router.post("")
async def save_progress(progress: ProgressIn):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        cursor = await db.execute(
            "SELECT attempts, used_solution FROM task_progress WHERE lesson_id = ? AND task_id = ?",
            (progress.lesson_id, progress.task_id),
        )
        row = await cursor.fetchone()
        if row is None:
            await db.execute(
                """
                INSERT INTO task_progress (lesson_id, task_id, attempts, used_solution)
                VALUES (?, ?, 1, ?)
                """,
                (progress.lesson_id, progress.task_id, int(progress.used_solution)),
            )
        else:
            attempts, used_solution = row
            await db.execute(
                """
                UPDATE task_progress
                SET attempts = ?, used_solution = ?, completed_at = CURRENT_TIMESTAMP
                WHERE lesson_id = ? AND task_id = ?
                """,
                (
                    attempts + 1,
                    max(used_solution, int(progress.used_solution)),
                    progress.lesson_id,
                    progress.task_id,
                ),
            )
        await db.commit()
    return {"status": "saved"}


@router.get("")
async def get_progress():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT lesson_id, task_id, completed_at, attempts, used_solution FROM task_progress"
        )
        rows = await cursor.fetchall()

    tasks = [dict(row) for row in rows]
    return {"tasks": tasks}
