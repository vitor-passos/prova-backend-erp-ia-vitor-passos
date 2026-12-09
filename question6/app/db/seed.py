import asyncio

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_senha
from app.db.session import SessionLocal, engine
from app.models.usuario import Usuario


async def main() -> None:
    async with SessionLocal() as session:
        email = settings.admin_email.strip().lower()
        existente = await session.scalar(select(Usuario).where(Usuario.email == email))
        if existente is None:
            session.add(Usuario(email=email, senha_hash=hash_senha(settings.admin_password)))
            await session.commit()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
