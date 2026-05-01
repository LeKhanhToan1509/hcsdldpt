"""
File-based Feature Storage

Lưu trữ:
- Vectors: data/vectors/{feature_type}.npy
- Filenames: data/vectors/{feature_type}_files.npy
"""

import os
import numpy as np
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = os.getenv("DATA_DIR", "data")
VECTORS_DIR = os.path.join(DATA_DIR, "vectors")


def init_db():
    os.makedirs(VECTORS_DIR, exist_ok=True)


def _get_paths(feature_type: str):
    vectors_path = os.path.join(VECTORS_DIR, f"{feature_type}.npy")
    files_path = os.path.join(VECTORS_DIR, f"{feature_type}_files.npy")
    return vectors_path, files_path


def insert_features_batch(feature_type: str, data: list[tuple[str, np.ndarray]]):
    vectors_path, files_path = _get_paths(feature_type)

    filenames = np.array([filename for filename, _ in data])
    features = np.array([feature for _, feature in data])

    if os.path.exists(vectors_path):
        existing_features = np.load(vectors_path)
        existing_files = np.load(files_path, allow_pickle=True)

        existing_dict = {f: i for i, f in enumerate(existing_files)}

        new_filenames = []
        new_features = []

        for filename, feature in data:
            if filename in existing_dict:
                idx = existing_dict[filename]
                existing_features[idx] = feature
            else:
                new_filenames.append(filename)
                new_features.append(feature)

        if new_features:
            filenames = np.concatenate([existing_files, np.array(new_filenames)])
            features = np.concatenate([existing_features, np.array(new_features)])
        else:
            filenames = existing_files
            features = existing_features

    np.save(vectors_path, features)
    np.save(files_path, filenames)


def search_similar(query_feature: np.ndarray, feature_type: str, top_k: int = 5):
    vectors_path, files_path = _get_paths(feature_type)

    if not os.path.exists(vectors_path):
        return []

    features = np.load(vectors_path)
    filenames = np.load(files_path, allow_pickle=True)

    query = query_feature.flatten()
    query_norm = query / (np.linalg.norm(query) + 1e-8)

    features_norm = features / (np.linalg.norm(features, axis=1, keepdims=True) + 1e-8)

    similarities = features_norm @ query_norm

    top_indices = np.argsort(similarities)[::-1][:top_k]

    results = [(filenames[i], float(similarities[i])) for i in top_indices]
    return results


def get_feature_count(feature_type: str = None) -> int:
    if feature_type:
        vectors_path, _ = _get_paths(feature_type)
        if os.path.exists(vectors_path):
            features = np.load(vectors_path)
            return len(features)
        return 0
    else:
        total = 0
        for ft in get_feature_types():
            total += get_feature_count(ft)
        return total


def get_feature_types() -> list[str]:
    if not os.path.exists(VECTORS_DIR):
        return []

    types = []
    for f in os.listdir(VECTORS_DIR):
        if f.endswith('.npy') and not f.endswith('_files.npy'):
            types.append(f[:-4])
    return types


def clear_features(feature_type: str = None):
    if feature_type:
        vectors_path, files_path = _get_paths(feature_type)
        if os.path.exists(vectors_path):
            os.remove(vectors_path)
        if os.path.exists(files_path):
            os.remove(files_path)
    else:
        if os.path.exists(VECTORS_DIR):
            for f in os.listdir(VECTORS_DIR):
                os.remove(os.path.join(VECTORS_DIR, f))
