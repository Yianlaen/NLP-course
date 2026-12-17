"""Local demo. The browser gets only the visible projection of a learner's state."""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from agents import Team
from copilot import Conflict, Copilot, Store, public

STATIC = Path(__file__).with_name('static')
Key = Annotated[str, Header(alias='X-Learner', pattern=r'^[a-f0-9]{32}$')]


class Start(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    rev: int
    background: str = Field(min_length=1, max_length=300)
    goal: str = Field(min_length=1, max_length=260)
    level: Literal['easy', 'medium', 'hard', 'auto']


class Turn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    rev: int
    action: Literal['hint', 'answer', 'question', 'reveal']
    text: str = Field(max_length=850, default='')


@asynccontextmanager
async def lifespan(app):
    team = Team() if os.getenv('OPENAI_API_KEY') else None
    app.state.engine = Copilot(team, Store())
    try:
        yield
    finally:
        if team:
            await team.close()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
app.mount('/static', StaticFiles(directory=STATIC), name='static')


@app.get('/')
def page():
    return FileResponse(STATIC / 'index.html')


@app.get('/api/state')
def state(key: Key, request: Request):
    engine = request.app.state.engine
    return dict(public(engine.db.get(key)), live=bool(engine.team))


@app.delete('/api/state')
def reset(key: Key, request: Request):
    request.app.state.engine.db.forget(key)
    return {'ok': True}


@app.post('/api/study')
async def study(command: Start | Turn, key: Key, request: Request):
    engine = request.app.state.engine
    snapshot = engine.db.get(key)
    if snapshot['rev'] != command.rev:
        raise HTTPException(409, '学习进度已更新，请刷新页面。')
    if not engine.team:
        raise HTTPException(503, '未配置 API 密钥，可先查看课堂回放。')
    try:
        if isinstance(command, Start):
            return await engine.start(key, snapshot, command.background, command.goal, command.level)
        if command.action in ('answer', 'question') and not command.text:
            raise HTTPException(422, '请写下你的解法或疑问。')
        return await engine.respond(key, snapshot, command.text, command.action)
    except HTTPException:
        raise
    except Conflict:
        raise HTTPException(409, '当前问题已结束或进度已更新，请刷新页面。')
    except Exception as exc:
        # Never forward raw provider errors, secrets or the answer key to the browser.
        print('Study turn failed:', type(exc).__name__, flush=True)
        raise HTTPException(503, '本次请求未完成，请检查网络或本地预算，也可查看课堂回放。')
