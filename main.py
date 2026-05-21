from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from database import init_db
from routers import auth, doctors, appointments, services, booking

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Запускается при старте сервера
    print("🚀 Запуск сервера...")
    await init_db()  # ← ЭТО СОЗДАЁТ ТАБЛИЦЫ
    print("✅ Сервер готов к работе")
    yield
    # Запускается при остановке
    print("👋 Сервер остановлен")

app = FastAPI(
    title="Medical Center API",
    version="1.0.0",
    lifespan=lifespan  # ← ДОБАВЛЯЕМ LIFESPAN
)

# CORS для Flutter приложения
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роутеры
app.include_router(auth.router)
app.include_router(doctors.router)
app.include_router(appointments.router)
app.include_router(services.router)
app.include_router(booking.router)


@app.get("/")
async def root():
    return {"message": "Medical Center API", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)