from fastapi import FastAPI

from app.database import engine, Base
from app.routers import projects

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="项目管理系统",
    description="一个项目管理 API，支持项目的增删改查操作",
    version="1.0.0",
)

app.include_router(projects.router, prefix="/api/v1")


@app.get("/health")
def health_check():
    return {"status": "ok"}
