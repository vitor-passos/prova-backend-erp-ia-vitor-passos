import asyncio
import sys

from sqlalchemy import text

from app.db.session import engine


async def main() -> None:
    for _ in range(30):
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            await engine.dispose()
            return
        except Exception:
            await asyncio.sleep(1)
    await engine.dispose()
    sys.exit("postgres indisponível")


if __name__ == "__main__":
    asyncio.run(main())
