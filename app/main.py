from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db.session import init_db
from app.routes.auth import router as auth_router
from app.routes.travel import router as travel_router
from app.routes.trip import me_router, router as trip_router

app = FastAPI(title="Japan Train Trip Planner API", version="0.1.0")

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", summary="根路由")
async def root():
    return {"message": "API is running"}


@app.get("/health", summary="健康检查")
async def health():
    return {"status": "ok"}


# Travel routes
app.include_router(auth_router)
app.include_router(travel_router)
app.include_router(trip_router)
app.include_router(me_router)

@app.on_event("startup")
def on_startup():
    init_db()

# 启动命令示例： uvicorn app.main:app --reload
