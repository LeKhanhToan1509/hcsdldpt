from .base import BaseFeatureExtractor
from .histogram import HistogramExtractor
from .shape import ShapeExtractor
from .texture import TextureExtractor
from .color_moments import ColorMomentsExtractor
from .hog import HOGExtractor

EXTRACTORS = {
    'histogram': HistogramExtractor,
    'shape': ShapeExtractor,
    'texture': TextureExtractor,
    'color_moments': ColorMomentsExtractor,
    'hog': HOGExtractor,
}


def get_extractor(name: str) -> BaseFeatureExtractor:
    if name not in EXTRACTORS:
        raise ValueError(f"Unknown extractor: {name}. Available: {list(EXTRACTORS.keys())}")
    return EXTRACTORS[name]()


def get_all_extractors() -> list[BaseFeatureExtractor]:
    return [cls() for cls in EXTRACTORS.values()]
