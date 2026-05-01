import os
import base64
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Form
from fastapi.responses import FileResponse
from typing import Optional
import cv2
import numpy as np
from dotenv import load_dotenv

from features import get_extractor, EXTRACTORS
from preprocess import preprocess
from db import search_similar, get_feature_count

load_dotenv()

router = APIRouter()

FISH_DIR = os.getenv("FISH_DIR", "fish")


@router.post("/")
async def search(
    file: UploadFile = File(...),
    top_k: int = Form(default=10),
    use_histogram: bool = Form(default=True),
    use_shape: bool = Form(default=True),
    use_texture: bool = Form(default=True),
    use_color_moments: bool = Form(default=False),
    use_hog: bool = Form(default=False),
    weight_histogram: float = Form(default=0.35),
    weight_shape: float = Form(default=0.25),
    weight_texture: float = Form(default=0.2),
    weight_color_moments: float = Form(default=0.1),
    weight_hog: float = Form(default=0.1),
):
    """
    Tìm kiếm ảnh cá tương tự với multi-feature weighted scoring.

    - use_histogram, use_shape, use_texture: Chọn features để dùng
    - weight_*: Trọng số cho từng feature (tự động normalize)
    """
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image")

    final, mask, results = preprocess(image)

    # Xác định features được chọn
    selected_features = []
    weights = []

    if use_histogram and get_feature_count('histogram') > 0:
        selected_features.append('histogram')
        weights.append(weight_histogram)

    if use_shape and get_feature_count('shape') > 0:
        selected_features.append('shape')
        weights.append(weight_shape)

    if use_texture and get_feature_count('texture') > 0:
        selected_features.append('texture')
        weights.append(weight_texture)

    if use_color_moments and get_feature_count('color_moments') > 0:
        selected_features.append('color_moments')
        weights.append(weight_color_moments)

    if use_hog and get_feature_count('hog') > 0:
        selected_features.append('hog')
        weights.append(weight_hog)

    if not selected_features:
        raise HTTPException(status_code=400, detail="No features available in database")

    # Normalize weights
    total_weight = sum(weights)
    weights = [w / total_weight for w in weights]

    # Search với từng feature
    all_scores = {}  # filename -> {feature: score}

    for feature_type, weight in zip(selected_features, weights):
        extractor = get_extractor(feature_type)
        feature = extractor.extract(final, mask)

        # Lấy nhiều kết quả hơn để merge
        results_list = search_similar(feature, feature_type, top_k=50)

        for filename, similarity in results_list:
            if filename not in all_scores:
                all_scores[filename] = {'scores': {}, 'weighted_sum': 0}
            all_scores[filename]['scores'][feature_type] = similarity
            all_scores[filename]['weighted_sum'] += similarity * weight

    # Sort theo weighted score
    sorted_results = sorted(
        all_scores.items(),
        key=lambda x: x[1]['weighted_sum'],
        reverse=True
    )[:top_k]

    # Build response
    response_results = []
    for filename, data in sorted_results:
        img_path = os.path.join(FISH_DIR, filename)
        thumbnail = None

        if os.path.exists(img_path):
            img = cv2.imread(img_path)
            if img is not None:
                img_small = cv2.resize(img, (150, 100))
                _, buffer = cv2.imencode('.jpg', img_small)
                thumbnail = base64.b64encode(buffer).decode('utf-8')

        response_results.append({
            "filename": filename,
            "similarity": round(data['weighted_sum'] * 100, 1),
            "scores": {k: round(v * 100, 1) for k, v in data['scores'].items()},
            "thumbnail": thumbnail
        })

    _, query_buffer = cv2.imencode('.jpg', cv2.resize(final, (150, 100)))
    query_thumbnail = base64.b64encode(query_buffer).decode('utf-8')

    return {
        "query_thumbnail": query_thumbnail,
        "features_used": selected_features,
        "weights": {f: round(w, 2) for f, w in zip(selected_features, weights)},
        "results": response_results,
        "total_results": len(response_results)
    }


@router.get("/image/{filename}")
async def get_image(filename: str):
    img_path = os.path.join(FISH_DIR, filename)

    if not os.path.exists(img_path):
        raise HTTPException(status_code=404, detail="Image not found")

    return FileResponse(img_path)
