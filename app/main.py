from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import select
from pydantic import BaseModel, Field
from datetime import datetime, timezone
import hashlib, hmac, json, urllib.parse, os
from .db import Base, engine, get_db
from .models import Task, Event, Transaction
from .config import BOT_TOKEN, ALLOW_DEV_AUTH, TELEGRAM_USER_ID
from .sheets import fetch_sheet

Base.metadata.create_all(bind=engine)
app = FastAPI(title="LifeStats API", version="0.1.0")
app.mount("/static", StaticFiles(directory="/app/web"), name="static")

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    priority: str = "normal"

class TransactionIn(BaseModel):
    kind: str
    amount: float = Field(gt=0)
    category: str = "Другое"
    note: str = ""

def verify_telegram(init_data: str):
    if not BOT_TOKEN:
        return ALLOW_DEV_AUTH
    if not init_data:
        return False
    try:
        pairs = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True))
        received_hash = pairs.pop("hash")
        data_check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calculated = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calculated, received_hash):
            return False
        user = json.loads(pairs.get("user", "{}"))
        return not TELEGRAM_USER_ID or int(user.get("id", 0)) == TELEGRAM_USER_ID
    except Exception:
        return False

@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.url.path not in ("/api/health",):
        init_data = request.headers.get("X-Telegram-Init-Data", "")
        if not verify_telegram(init_data):
            return __import__("fastapi").responses.JSONResponse({"detail":"Unauthorized: open inside your Telegram bot or enable dev auth"}, status_code=401)
    return await call_next(request)

@app.get("/")
def index():
    return FileResponse("/app/web/index.html")

@app.get("/api/health")
def health():
    return {"ok": True, "service": "lifestats"}

@app.get("/api/tasks")
def tasks(db: Session = Depends(get_db)):
    rows = db.scalars(select(Task).order_by(Task.done, Task.created_at.desc())).all()
    return [{"id":x.id,"title":x.title,"priority":x.priority,"done":x.done,"due_at":x.due_at.isoformat() if x.due_at else None} for x in rows]

@app.post("/api/tasks")
def add_task(data: TaskIn, db: Session = Depends(get_db)):
    item = Task(title=data.title.strip(), priority=data.priority)
    db.add(item); db.commit(); db.refresh(item)
    return {"id":item.id,"title":item.title,"priority":item.priority,"done":item.done}

@app.patch("/api/tasks/{task_id}/done")
def complete_task(task_id: int, db: Session = Depends(get_db)):
    item = db.get(Task, task_id)
    if not item: raise HTTPException(404, "Задача не найдена")
    item.done = not item.done
    db.commit()
    return {"ok":True,"done":item.done}

@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    item = db.get(Task, task_id)
    if not item: raise HTTPException(404, "Задача не найдена")
    db.delete(item); db.commit()
    return {"ok":True}

@app.get("/api/events")
def events(db: Session = Depends(get_db)):
    rows = db.scalars(select(Event).where(Event.cancelled == False).order_by(Event.starts_at)).all()
    return [{"id":x.id,"title":x.title,"starts_at":x.starts_at.isoformat(),"ends_at":x.ends_at.isoformat() if x.ends_at else None,"location":x.location,"source":x.source} for x in rows]

@app.post("/api/transactions")
def add_transaction(data: TransactionIn, db: Session = Depends(get_db)):
    if data.kind not in ("income","expense"): raise HTTPException(400,"kind должен быть income или expense")
    item=Transaction(kind=data.kind,amount=data.amount,category=data.category,note=data.note)
    db.add(item); db.commit(); db.refresh(item)
    return {"id":item.id,"kind":item.kind,"amount":float(item.amount),"category":item.category}

@app.get("/api/transactions")
def transactions(db: Session = Depends(get_db)):
    rows=db.scalars(select(Transaction).order_by(Transaction.created_at.desc())).all()
    return [{"id":x.id,"kind":x.kind,"amount":float(x.amount),"category":x.category,"note":x.note,"created_at":x.created_at.isoformat()} for x in rows]

@app.get("/api/finance/summary")
def finance_summary(db: Session = Depends(get_db)):
    rows=db.scalars(select(Transaction)).all()
    income=sum(float(x.amount) for x in rows if x.kind=="income")
    expense=sum(float(x.amount) for x in rows if x.kind=="expense")
    return {"income":round(income,2),"expense":round(expense,2),"balance":round(income-expense,2)}

@app.get("/api/schedule/preview")
async def schedule_preview():
    try: return await fetch_sheet()
    except Exception as e: return {"ok":False,"error":str(e),"hint":"Проверьте доступ по ссылке и правильность GOOGLE_SHEET_GID"}
