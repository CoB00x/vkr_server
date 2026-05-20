from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@db:5432/medical_center")

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

async def init_db():
    """Создаёт все таблицы в базе данных"""
    async with engine.begin() as conn:
        # Импортируем все модели здесь, чтобы Base знал о них
        from models import User, Doctor, Service, Appointment
        await conn.run_sync(Base.metadata.create_all)
    print("✅ База данных инициализирована, таблицы созданы")