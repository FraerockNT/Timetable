import asyncio, os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, WebAppInfo
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from sqlalchemy import select
from app.db import Base, engine, SessionLocal
from app.models import Task, Transaction
from app.config import BOT_TOKEN, WEBAPP_URL, TELEGRAM_USER_ID

async def run_bot():
    if not BOT_TOKEN:
        print("BOT_TOKEN не задан; бот не запущен")
        while True: await asyncio.sleep(3600)
    Base.metadata.create_all(bind=engine)
    bot=Bot(BOT_TOKEN)
    dp=Dispatcher()
    kb=ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="Открыть LifeStats", web_app=WebAppInfo(url=WEBAPP_URL))],
        [KeyboardButton(text="Мой день"), KeyboardButton(text="Мои задачи")]
    ], resize_keyboard=True)
    def allowed(message):
        return not TELEGRAM_USER_ID or (message.from_user and message.from_user.id==TELEGRAM_USER_ID)

    @dp.message(CommandStart())
    async def start(message: Message):
        if not allowed(message): return
        await message.answer("LifeStats запущен. Добавляй задачи сообщением или открывай приложение.", reply_markup=kb)

    @dp.message(Command("today"))
    @dp.message(F.text=="Мой день")
    async def today(message: Message):
        if not allowed(message): return
        with SessionLocal() as db:
            items=db.scalars(select(Task).where(Task.done==False).order_by(Task.created_at.desc()).limit(10)).all()
        text="На сегодня пока нет задач." if not items else "Твои незавершённые задачи:\n" + "\n".join(f"• {x.title}" for x in items)
        await message.answer(text, reply_markup=kb)

    @dp.message(Command("tasks"))
    @dp.message(F.text=="Мои задачи")
    async def tasks(message: Message):
        await today(message)

    @dp.message(F.text)
    async def add_task(message: Message):
        if not allowed(message): return
        text=message.text.strip()
        if text.startswith("/"): return
        if text.lower().startswith("расход "):
            parts=text.split(maxsplit=2)
            if len(parts)<2: return await message.answer("Напиши, например: расход 12.50 кофе")
            try: amount=float(parts[1].replace(",","."))
            except ValueError: return await message.answer("Не понял сумму. Пример: расход 12.50 кофе")
            with SessionLocal() as db:
                db.add(Transaction(kind="expense",amount=amount,category="Другое",note=parts[2] if len(parts)>2 else ""))
                db.commit()
            return await message.answer(f"Расход {amount:.2f} добавлен.", reply_markup=kb)
        if text.lower().startswith("доход "):
            parts=text.split(maxsplit=2)
            try: amount=float(parts[1].replace(",","."))
            except Exception: return await message.answer("Пример: доход 500 стипендия")
            with SessionLocal() as db:
                db.add(Transaction(kind="income",amount=amount,category="Доход",note=parts[2] if len(parts)>2 else ""))
                db.commit()
            return await message.answer(f"Доход {amount:.2f} добавлен.", reply_markup=kb)
        with SessionLocal() as db:
            db.add(Task(title=text[:300],priority="urgent" if "срочно" in text.lower() else "normal"))
            db.commit()
        await message.answer("Добавил задачу: "+text[:300], reply_markup=kb)

    await dp.start_polling(bot)

