from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from psycopg_pool import PoolTimeout

from app.core.database import pool
from app.core.exceptions import register_exception_handlers
from app.core.storage import close_shared_storage_service
from app.modules.authentication.router import router as auth_router
from app.modules.calendar.router import router as calendar_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.insights.router import router as productivity_router
from app.modules.profile.router import router as profile_router
from app.modules.task.router import router as task_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    pool.wait(timeout=10)

    app.state.db_pool = pool

    yield

    close_shared_storage_service()
    pool.close()


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(task_router)
app.include_router(productivity_router)
app.include_router(dashboard_router)
app.include_router(calendar_router)


@app.get("/hii")
def root():
    return {"message": "Welcome to DayMark Backend"}


@app.get("/db-check")
def database_check():
    try:
        with pool.connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_database()")
                database_name = cursor.fetchone()[0]

        return {
            "connected": True,
            "database": database_name,
        }

    except PoolTimeout:
        return {
            "connected": False,
            "message": "Database connection pool timeout",
        }
