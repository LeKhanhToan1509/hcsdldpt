"""
Color Moments Feature Extractor

Color Moments là phương pháp mô tả phân phối màu sắc bằng các moment thống kê.
Compact hơn histogram (27 chiều vs 144 chiều) nhưng vẫn capture được thông tin màu.

3 Moments:
1. Mean (Moment bậc 1) - Màu trung bình
2. Standard Deviation (Moment bậc 2) - Độ phân tán màu
3. Skewness (Moment bậc 3) - Độ lệch phân phối

Chia 3 phần (Head, Body, Tail) × 3 channels (R, G, B) × 3 moments = 27 chiều
"""

import cv2
import numpy as np
from scipy import stats
from ..base import BaseFeatureExtractor


class ColorMomentsExtractor(BaseFeatureExtractor):
    name = "color_moments"
    description = "Color Moments (Mean, Std, Skewness) - compact color descriptor"
    dimension = 27  # 3 parts × 3 channels × 3 moments

    def extract(self, image: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Trích xuất Color Moments từ ảnh cá.
        """
        h, w = image.shape[:2]

        parts = {
            'head': (0, w // 4),
            'body': (w // 4, 3 * w // 4),
            'tail': (3 * w // 4, w)
        }

        all_moments = []

        for part_name, (x_start, x_end) in parts.items():
            # Tạo mask cho phần này
            part_mask = np.zeros((h, w), dtype=np.uint8)
            part_mask[:, x_start:x_end] = 1
            part_mask = part_mask & mask

            # Lấy pixels thuộc cá trong phần này
            pixels = image[part_mask > 0]

            if len(pixels) > 10:
                # Tính moments cho từng channel (BGR -> RGB)
                for channel_idx in [2, 1, 0]:  # R, G, B
                    channel_values = pixels[:, channel_idx].astype(np.float64)

                    # Normalize về [0, 1]
                    channel_values = channel_values / 255.0

                    # Moment 1: Mean (trung bình)
                    mean = np.mean(channel_values)

                    # Moment 2: Standard Deviation (độ lệch chuẩn)
                    std = np.std(channel_values)

                    # Moment 3: Skewness (độ lệch)
                    # Skewness = E[(X - μ)³] / σ³
                    if std > 1e-10:
                        skewness = stats.skew(channel_values)
                        # Normalize skewness về [-1, 1] (thường trong khoảng [-3, 3])
                        skewness = np.clip(skewness / 3.0, -1, 1)
                    else:
                        skewness = 0

                    all_moments.extend([mean, std, skewness])
            else:
                # Không đủ pixels
                all_moments.extend([0] * 9)  # 3 channels × 3 moments

        return np.array(all_moments)

    def get_visualization(self, image: np.ndarray, mask: np.ndarray) -> dict:
        """Trả về data để visualize."""
        h, w = image.shape[:2]

        parts = {
            'head': (0, w // 4),
            'body': (w // 4, 3 * w // 4),
            'tail': (3 * w // 4, w)
        }

        result = {
            'parts': {},
            'feature_vector': []
        }

        all_moments = []

        for part_name, (x_start, x_end) in parts.items():
            part_mask = np.zeros((h, w), dtype=np.uint8)
            part_mask[:, x_start:x_end] = 1
            part_mask = part_mask & mask

            pixels = image[part_mask > 0]
            pixel_count = len(pixels)

            part_data = {
                'pixel_count': pixel_count,
                'channels': {},
                'x_range': [x_start, x_end]
            }

            if pixel_count > 10:
                for channel_name, channel_idx in [('R', 2), ('G', 1), ('B', 0)]:
                    channel_values = pixels[:, channel_idx].astype(np.float64) / 255.0

                    mean = float(np.mean(channel_values))
                    std = float(np.std(channel_values))

                    if std > 1e-10:
                        skewness = float(stats.skew(channel_values))
                        skewness_norm = np.clip(skewness / 3.0, -1, 1)
                    else:
                        skewness = 0
                        skewness_norm = 0

                    part_data['channels'][channel_name] = {
                        'mean': round(mean, 4),
                        'std': round(std, 4),
                        'skewness': round(skewness, 4),
                        'skewness_norm': round(skewness_norm, 4)
                    }

                    all_moments.extend([mean, std, skewness_norm])
            else:
                for channel_name in ['R', 'G', 'B']:
                    part_data['channels'][channel_name] = {
                        'mean': 0, 'std': 0, 'skewness': 0, 'skewness_norm': 0
                    }
                all_moments.extend([0] * 9)

            result['parts'][part_name] = part_data

        result['feature_vector'] = all_moments

        return result
