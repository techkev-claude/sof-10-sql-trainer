import logging

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from routers import lessons, progress

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sql-trainer")

app = FastAPI(title="SQL-Trainer")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.include_router(lessons.router)
app.include_router(progress.router)


@app.on_event("startup")
async def on_startup():
    lessons.load_lessons()
    await progress.init_progress_db()


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/")
async def root():
    return RedirectResponse(url="/lessons")


@app.get("/lessons")
async def lessons_overview(request: Request):
    return templates.TemplateResponse(
        "index.html", {"request": request, "lessons": lessons._lessons_sorted}
    )


@app.get("/lessons/{lesson_id}")
async def lesson_detail(request: Request, lesson_id: str):
    return templates.TemplateResponse(
        "lesson.html", {"request": request, "lesson_id": lesson_id}
    )


@app.get("/sandbox")
async def sandbox(request: Request):
    return templates.TemplateResponse("sandbox.html", {"request": request})
