from abc import ABC, abstractmethod
import numpy as np


class BaseFeatureExtractor(ABC):
    name: str = "base"
    description: str = "Base feature extractor"
    dimension: int = 0

    @abstractmethod
    def extract(self, image: np.ndarray, mask: np.ndarray) -> np.ndarray:
        pass

    @abstractmethod
    def get_visualization(self, image: np.ndarray, mask: np.ndarray) -> dict:
        pass

    def get_info(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "dimension": self.dimension,
        }
