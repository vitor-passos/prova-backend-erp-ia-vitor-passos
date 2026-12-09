import asyncio
from decimal import Decimal

from sqlalchemy import func, select

from app.db.session import SessionLocal, engine
from app.models.produto import Produto

EXEMPLOS = (
    ("Caderno", Decimal("15.90"), 20),
    ("Caneta", Decimal("3.50"), 4),
    ("Monitor", Decimal("899.00"), 8),
)


async def main() -> None:
    async with SessionLocal() as session:
        total = await session.scalar(select(func.count()).select_from(Produto))
        if not total:
            session.add_all(
                Produto(nome=nome, preco=preco, quantidade_em_estoque=quantidade)
                for nome, preco, quantidade in EXEMPLOS
            )
            await session.commit()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
