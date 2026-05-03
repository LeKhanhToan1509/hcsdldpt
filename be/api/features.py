import os
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
import cv2
import numpy as np

from features import get_extractor, get_all_extractors, EXTRACTORS
from preprocess import preprocess
from db import get_feature_count, get_feature_types

router = APIRouter()


@router.get("/")
async def list_features():
    extractors = get_all_extractors()
    return {
        "features": [e.get_info() for e in extractors],
        "total": len(extractors)
    }


@router.get("/{feature_type}")
async def get_feature_info(feature_type: str):
    if feature_type not in EXTRACTORS:
        raise HTTPException(status_code=404, detail=f"Feature type '{feature_type}' not found")

    extractor = get_extractor(feature_type)
    count = get_feature_count(feature_type)

    readme_path = Path(os.path.dirname(__file__)).parent / "features" / Path(feature_type).name / "README.md"
    readme = ""
    if os.path.exists(readme_path):
        with open(readme_path, "r", encoding="utf-8") as f:
            readme = f.read()

    return {
        **extractor.get_info(),
        "count_in_db": count,
        "readme": readme
    }


@router.post("/{feature_type}/extract")
async def extract_feature(feature_type: str, file: UploadFile = File(...)):
    if feature_type not in EXTRACTORS:
        raise HTTPException(status_code=404, detail=f"Feature type '{feature_type}' not found")

    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image")

    final, mask, results = preprocess(image)

    extractor = get_extractor(feature_type)
    visualization = extractor.get_visualization(final, mask)

    return {
        "feature_type": feature_type,
        "dimension": extractor.dimension,
        "visualization": visualization,
        "preprocessing": {
            "angle": results.get("angle", 0),
            "final_size": [256, 128]
        }
    }


@router.get("/stats/all")
async def get_stats():
    types = get_feature_types()
    stats = {}
    for t in types:
        stats[t] = get_feature_count(t)

    return {
        "feature_types": types,
        "counts": stats,
        "total": sum(stats.values())
    }
