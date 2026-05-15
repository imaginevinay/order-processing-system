from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.database import engine, Base
from app.jobs.scheduler import start_scheduler, stop_scheduler
from app.routers.orders import router as orders_router
from app.config import SCHEDULER_INTERVAL_MINUTES

@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup : create tables + start scheduler
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    start_scheduler()
    yield
    # shutdown scheduler
    stop_scheduler()

app = FastAPI(
    title= "Order Processing System",
    description="E-commerce Order Processing API",
    version="1.0.0",
    lifespan=lifespan
    )

app.include_router(orders_router)

@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}