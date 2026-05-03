"""
Feature Database Builder

Pipeline xử lý toàn bộ ảnh cá:
1. Đọc tất cả ảnh từ folder
2. Với mỗi ảnh: preprocess → extract feature
3. Loại bỏ outliers (z-score > 3)
4. Normalize về [0, 1]
5. Lưu vào file .npy

Usage:
    python -m features.main                    # Build tất cả features
    python -m features.main --features histogram  # Chỉ build histogram
    python -m features.main --rebuild          # Xóa và build lại
"""

import os
import sys
import cv2
import numpy as np
from tqdm import tqdm
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

from db import init_db, insert_features_batch, get_feature_count, clear_features
from preprocess import preprocess
from features import get_all_extractors, get_extractor

FISH_DIR = os.getenv("FISH_DIR", "fish")


def remove_outliers(features, threshold=3):
    """
    BƯỚC 3: Loại bỏ outliers bằng z-score

    Outlier = ảnh có feature khác biệt quá nhiều so với trung bình.
    Có thể do:
    - Ảnh bị lỗi (không phải cá)
    - GrabCut tách nền sai
    - Ảnh quá khác biệt

    z-score = (x - mean) / std
    Nếu |z-score| > 3 ở BẤT KỲ chiều nào → loại bỏ
    """
    mean = np.mean(features, axis=0)
    std = np.std(features, axis=0) + 1e-8  # Tránh chia 0
    z_scores = np.abs((features - mean) / std)
    mask = np.all(z_scores < threshold, axis=1)  # Tất cả chiều < 3
    return mask


def normalize_features(features):
    """
    BƯỚC 4: Min-max normalization

    Chuẩn hóa về [0, 1] để:
    - Các chiều có cùng scale
    - Cosine similarity hoạt động tốt hơn

    Formula: x_norm = (x - min) / (max - min)
    """
    min_vals = features.min(axis=0)
    max_vals = features.max(axis=0)
    range_vals = max_vals - min_vals + 1e-8
    return (features - min_vals) / range_vals


def build_database(fish_dir: str = "fish", feature_types: list[str] = None):
    """
    Build feature database cho tất cả ảnh cá.

    Args:
        fish_dir: Folder chứa ảnh cá
        feature_types: List feature cần extract (None = tất cả)
    """
    # ========== KHỞI TẠO DATABASE ==========
    print("Initializing database...")
    init_db()

    # ========== BƯỚC 1: TÌM TẤT CẢ ẢNH ==========
    extensions = {'.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG'}
    image_files = [f for f in os.listdir(fish_dir) if os.path.splitext(f)[1] in extensions]
    print(f"Found {len(image_files)} images")

    # Lấy danh sách extractors
    if feature_types:
        extractors = [get_extractor(t) for t in feature_types]
    else:
        extractors = get_all_extractors()

    # ========== XỬ LÝ TỪNG LOẠI FEATURE ==========
    for extractor in extractors:
        print(f"\n{'='*50}")
        print(f"Processing: {extractor.name}")
        print(f"Description: {extractor.description}")
        print(f"{'='*50}")

        features_data = []
        all_features = []

        for filename in tqdm(image_files, desc=f"Extracting {extractor.name}"):
            filepath = os.path.join(fish_dir, filename)

            try:
                img_array = np.fromfile(filepath, np.uint8)
                image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
                if image is None:
                    continue

                # Preprocess: tách nền → xoay → resize
                final, mask, _ = preprocess(image)

                # Extract feature (histogram, etc.)
                feature = extractor.extract(final, mask)

                features_data.append((filename, feature))
                all_features.append(feature)

            except Exception as e:
                print(f"Error {filename}: {e}")
                continue

        if not features_data:
            print(f"No features extracted for {extractor.name}")
            continue

        print(f"Extracted {len(features_data)} features")

        # ========== BƯỚC 3: LOẠI BỎ OUTLIERS ==========
        all_features = np.array(all_features)
        keep_mask = remove_outliers(all_features)
        features_data_clean = [features_data[i] for i in range(len(features_data)) if keep_mask[i]]
        print(f"After removing outliers: {len(features_data_clean)}")

        # ========== BƯỚC 4: NORMALIZE ==========11
        features_only = np.array([f for _, f in features_data_clean])
        features_norm = normalize_features(features_only)

        # Ghép lại với filename
        final_data = [(filename, features_norm[i]) for i, (filename, _) in enumerate(features_data_clean)]

        # ========== BƯỚC 5: LƯU VÀO FILE ==========
        print(f"Saving to .npy files...")
        insert_features_batch(extractor.name, final_data)

        print(f"Done! Total {extractor.name} features: {get_feature_count(extractor.name)}")


def rebuild_single(feature_type: str, fish_dir: str = "fish"):
    """Xóa và build lại 1 loại feature."""
    print(f"Rebuilding {feature_type}...")
    clear_features(feature_type)
    build_database(fish_dir, [feature_type])


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build feature database")
    parser.add_argument("--fish-dir", default=FISH_DIR, help="Directory containing fish images")
    parser.add_argument("--features", nargs="+", help="Feature types to extract (default: all)")
    parser.add_argument("--rebuild", action="store_true", help="Clear existing features before building")

    args = parser.parse_args()

    if args.rebuild and args.features:
        for ft in args.features:
            clear_features(ft)

    build_database(args.fish_dir, args.features)
