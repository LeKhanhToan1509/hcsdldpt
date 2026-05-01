from fastapi import APIRouter
from .features import router as features_router
from .search import router as search_router
from .preprocess import router as preprocess_router

api_router = APIRouter()
api_router.include_router(features_router, prefix="/features", tags=["features"])
api_router.include_router(search_router, prefix="/search", tags=["search"])
api_router.include_router(preprocess_router, prefix="/preprocess", tags=["preprocess"])
