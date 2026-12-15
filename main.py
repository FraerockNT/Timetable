import asyncio
import os
import uvicorn

from app.main import app
from bot.main import run_bot

async def main():
    bot_task = asyncio.create_task(run_bot())
    port = int(os.getenv("PORT", "3000"))
    config = uvicorn.Config(app, host="0.0.0.0", port=port, log_level="info")
    server = uvicorn.Server(config)
    try:
        await server.serve()
    finally:
        bot_task.cancel()
        try:
            await bot_task
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    asyncio.run(main())
