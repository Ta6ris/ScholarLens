"""Local research console. Serve only explicit, non-secret run artifacts."""

import json
import re
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Literal
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .models import Settings, Scope

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
root = Path("outputs")
archive = Path("results/demo")
jobs = Path("data/console")
lock = Lock()
processes = {}
files = (
    "coverage",
    "manifest",
    "evidence",
    "high_value_evidence",
    "important_people",
    "important_teams",
    "representative_ranking",
    "validation",
    "experiments",
    "ecosystem",
    "adoption",
    "research_evaluation",
    "ecosystem_impact",
)


def folder(run):
    if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", run):
        raise HTTPException(404)
    return root / run


@app.get("/api/runs")
def runs():
    settings = Settings()
    names = [root / run for run in processes if (root / run / "coverage.json").is_file()]
    if (archive / "console.json").is_file():
        names.insert(0, root / "v98-full")
    return {
        "runs": [p.name for p in names],
        "model": settings.openai_model,
        "enabled": settings.llm_enabled,
        "rpm": settings.openai_requests_per_minute,
        "profiles": {
            n: json.loads(Path(f"configs/{n}.json").read_text(encoding="utf8"))
            for n in ("quick", "standard", "deep")
        },
    }


@app.get("/api/result/{run}")
def result(run: str):
    path = folder(run)
    if run == "v98-full":
        snapshot = archive / "console.json"
        if not snapshot.is_file():
            raise HTTPException(404)
        data = json.loads(snapshot.read_bytes())
        data["benchmark"] = {"metrics": json.loads((archive / "experiments.json").read_bytes())}
        impact = snapshot.with_name("ecosystem_impact.json")
        if impact.is_file():
            supplement = json.loads(impact.read_bytes())
            data["ecosystem_impact"] = supplement
            if "assets" in supplement:
                data["ecosystem"] = supplement["assets"]
        return data
    if not (path / "coverage.json").exists():
        raise HTTPException(404)
    if not run.startswith("web-") or not (jobs / (run + ".json")).is_file():
        raise HTTPException(404)
    return {
        name: json.loads((path / (name + ".json")).read_bytes())
        for name in (*files, "agent", "research_traces", "impact_claims")
        if (path / (name + ".json")).is_file()
    }


@app.api_route("/api/pdf/{digest}", methods=["GET", "HEAD"])
def pdf(digest: str):
    if not re.fullmatch("[a-f0-9]{64}", digest):
        raise HTTPException(404)
    path = Path("data/blobs") / digest[:2] / digest
    if not path.is_file():
        path = root / "experiments/main/cache/blobs" / digest[:2] / digest
    if not path.is_file():
        path = next((p for p in root.glob("*/cache/blobs/" + digest[:2] + "/" + digest) if p.is_file()), path)
    if not path.is_file():
        raise HTTPException(404)
    with path.open("rb") as stream:
        if b"%PDF-" not in stream.read(1024):
            raise HTTPException(404)
    return FileResponse(path, media_type="application/pdf")


@app.get("/api/live")
def live():
    database = Path("data/citationscope.sqlite3")
    if not database.exists():
        return []
    connection = sqlite3.connect(database)
    try:
        rows = connection.execute("""SELECT run,payload FROM state WHERE key='manifest'
            ORDER BY rowid DESC LIMIT 30""").fetchall()
        output = []
        for run, raw in rows:
            if run not in processes:
                continue
            if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", run):
                continue
            recent = connection.execute(
                "SELECT kind,at,payload FROM events WHERE run=? ORDER BY id DESC LIMIT 1", (run,)
            ).fetchone()
            if not recent or recent[0] == "phase_end" and run not in processes:
                continue
            count = len(list((root / run / "results").glob("*.json")))
            task = connection.execute(
                "SELECT payload FROM state WHERE run=? AND key='active_task'", (run,)
            ).fetchone()
            process = processes.get(run)
            status = (
                "外部任务"
                if not process
                else "运行中"
                if process.poll() is None
                else "已结束"
                if process.returncode == 0
                else "已暂停或失败"
            )
            output.append(
                dict(
                    run=run,
                    count=count,
                    stage=recent[0],
                    at=recent[1],
                    status=status,
                    task=json.loads(task[0]) if task else None,
                    limit=json.loads(raw)["scope"]["fulltext_limit"],
                )
            )
        return output
    finally:
        connection.close()


class Launch(BaseModel):
    profile: Literal["quick", "standard", "deep"] = "quick"
    focus: str = Field(default="", max_length=120)
    representatives: int = Field(ge=1, le=6)
    fulltext_limit: int = Field(ge=1, le=100)
    scholar: str = Field(min_length=1, max_length=80)
    scholar_zh: str = Field(min_length=1, max_length=40)
    institution: str = Field(min_length=1, max_length=150)
    institution_zh: str = Field(min_length=1, max_length=100)
    homepage: str = Field(pattern=r"^https://[a-zA-Z0-9.-]+\.(edu\.cn|edu|ac\.cn|github\.io)/[^\s]*$")
    from_year: int = Field(ge=1800, le=datetime.now().year)


def guard(request):
    if request.headers.get("x-scholar-console") != "local" or request.headers.get("origin") != str(
        request.base_url
    ).rstrip("/"):
        raise HTTPException(403)


def start(run, config):
    with lock:
        if any(process.poll() is None for process in processes.values()):
            raise HTTPException(409, "已有网站任务正在执行")
        with (jobs / (run + ".log")).open("ab") as log:
            processes[run] = subprocess.Popen(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-m",
                    "citationscope.cli",
                    "--config",
                    str(config),
                    "--run-id",
                    run,
                    "run",
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
            )
    return {"run": run}


@app.post("/api/start")
def launch(request: Request, form: Launch):
    guard(request)
    config = runs()["profiles"][form.profile] | form.model_dump(exclude={"profile"})
    if config["fulltext_limit"] < config["representatives"]:
        raise HTTPException(422, "正式调查预算少于代表作数")
    run = datetime.now().strftime("web-%Y%m%d-") + uuid4().hex[:8]
    jobs.mkdir(parents=True, exist_ok=True)
    path = jobs / (run + ".json")
    path.write_text(Scope.model_validate(config).model_dump_json(), encoding="utf8")
    return start(run, path)


@app.post("/api/control/{run}/{action}")
def control(request: Request, run: str, action: Literal["pause", "resume"]):
    guard(request)
    folder(run)
    config = jobs / (run + ".json")
    if not config.exists():
        raise HTTPException(404)
    if action == "resume":
        return start(run, config)
    with lock:
        proc = processes.get(run)
        if proc and proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)
    return {"run": run}


class Preview(BaseModel):
    page: int = Field(ge=1)
    quote: str = Field(max_length=3000)


@app.post("/api/preview/{digest}")
def preview(digest: str, body: Preview):
    from .console_preview import render

    path = pdf(digest).path
    try:
        return render(path, body.page, body.quote)
    except (ValueError, IndexError, RuntimeError) as exc:
        raise HTTPException(422, "Cannot render page") from exc


app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True), name="console")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8765)
