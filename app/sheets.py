import csv, io
import httpx
from .config import GOOGLE_SHEET_ID, GOOGLE_SHEET_GID

def csv_export_url():
    return f"https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}/export?format=csv&gid={GOOGLE_SHEET_GID}"

async def fetch_sheet():
    if not GOOGLE_SHEET_ID or not GOOGLE_SHEET_GID:
        return {"ok": False, "error": "Не указаны GOOGLE_SHEET_ID и GOOGLE_SHEET_GID"}
    async with httpx.AsyncClient(follow_redirects=True, timeout=25) as client:
        response = await client.get(csv_export_url())
        response.raise_for_status()
    text = response.content.decode("utf-8-sig", errors="replace")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return {"ok": False, "error": "Лист пустой"}
    return {"ok": True, "headers": rows[0], "sample": rows[1:8], "row_count": len(rows)-1}

async def sync_sheet(db):
    # Намеренно не импортируем события автоматически, пока не проверена структура колонок.
    # Иначе можно ошибочно записать расписание другой группы или неверные даты.
    return await fetch_sheet()
