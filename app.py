from pathlib import Path
from urllib.parse import parse_qs

from dotenv import load_dotenv
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from groq import GroqError
from pydantic import BaseModel
from graph import run_support_system

load_dotenv()

app = FastAPI(title="Harness Engineering Multi-Agent System")

BASE_DIR = Path(__file__).resolve().parent

app.mount(
    "/static",
    StaticFiles(directory = BASE_DIR / "static"),
    name = "static"
)

templates = Jinja2Templates(directory = BASE_DIR / "templates")


class ChatRequest(BaseModel):
    message: str


SUPPORT_UNAVAILABLE = "The support service is temporarily unavailable. Please try again later."


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request = request,
        name = "index.html",
        context = {}
    )


@app.post("/", response_class=HTMLResponse)
async def submit_question(request: Request):
    body = await request.body()
    fields = parse_qs(body.decode("utf-8", errors="replace"))
    question = fields.get("question", [""])[0].strip()
    context = {"question": question}
    status_code = 200

    if not question:
        context["error"] = "Enter a question to continue."
        status_code = 400
    else:
        try:
            context["result"] = await run_in_threadpool(run_support_system, question)
        except GroqError:
            context["error"] = SUPPORT_UNAVAILABLE
            status_code = 502

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context=context,
        status_code=status_code,
    )


@app.post("/api/chat")
def chat(data: ChatRequest):
    try:
        return run_support_system(data.message)
    except GroqError as exc:
        raise HTTPException(status_code=502, detail=SUPPORT_UNAVAILABLE) from exc


if __name__ == "__main__":
    uvicorn.run("app:app", 
                host="0.0.0.0", 
                port=8000, 
                reload=True
            )
    
    
