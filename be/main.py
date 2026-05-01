from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import api_router
from db import init_db

app = FastAPI(
    title="Fish Feature Search API",
    description="API for fish image feature extraction and similarity search",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.on_event("startup")
async def startup():
    init_db()


@app.get("/")
async def root():
    return {
        "name": "Fish Feature Search API",
        "docs": "/docs",
        "endpoints": {
            "features": "/api/features",
            "search": "/api/search"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
