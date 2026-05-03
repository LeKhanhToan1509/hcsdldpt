"""
Texture Feature Extractor

Trích xuất đặc trưng kết cấu bề mặt (texture) từ ảnh cá:
1. LBP (Local Binary Pattern) - mô tả texture cục bộ
2. GLCM (Gray Level Co-occurrence Matrix) - thống kê texture

Chia 3 phần (Head, Body, Tail) như các extractor khác.
"""

import cv2
import numpy as np
from ..base import BaseFeatureExtractor


class TextureExtractor(BaseFeatureExtractor):
    name = "texture"
    description = "Texture Features (LBP + GLCM) - vảy, sọc, pattern"
    dimension = 78  # 3 parts × (18 LBP + 8 GLCM) = 78

    def __init__(self, lbp_radius: int = 1, lbp_points: int = 8):
        self.radius = lbp_radius
        self.n_points = lbp_points

    def extract(self, image: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Trích xuất texture features.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        parts = {
            'head': (0, w // 4),
            'body': (w // 4, 3 * w // 4),
            'tail': (3 * w // 4, w)
        }

        all_features = []

        for part_name, (x_start, x_end) in parts.items():
            part_mask = np.zeros((h, w), dtype=np.uint8)
            part_mask[:, x_start:x_end] = 1
            part_mask = part_mask & mask

            # LBP features
            lbp_hist = self._extract_lbp(gray, part_mask)

            # GLCM features
            glcm_features = self._extract_glcm(gray, part_mask)

            part_features = np.concatenate([lbp_hist, glcm_features])
            all_features.append(part_features)

        return np.concatenate(all_features)

    def _extract_lbp(self, gray: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Local Binary Pattern (LBP) - vectorized with NumPy.

        Ý tưởng:
        - Với mỗi pixel, so sánh với 8 neighbors
        - Tạo mã 8-bit dựa trên so sánh (1 nếu neighbor >= center)
        - Histogram của các mã LBP mô tả texture

        Uniform LBP:
        - Chỉ giữ các pattern có <= 2 transitions (0→1 hoặc 1→0)
        - Giảm từ 256 bins xuống ~59 bins
        - Robust hơn với noise
        """
        # Vectorized LBP computation
        padded = np.pad(gray, 1, mode='edge')
        neighbors = [
            padded[:-2, :-2], padded[:-2, 1:-1], padded[:-2, 2:],
            padded[1:-1, 2:], padded[2:, 2:], padded[2:, 1:-1],
            padded[2:, :-2], padded[1:-1, :-2]
        ]
        center = padded[1:-1, 1:-1]
        lbp = np.zeros_like(center, dtype=np.uint8)
        for i, neighbor in enumerate(neighbors):
            lbp |= (neighbor >= center).astype(np.uint8) << i

        # Vectorized uniform map (256 values)
        vals = np.arange(256, dtype=np.uint8)
        binary = ((vals[:, None] >> np.arange(8)) & 1).astype(np.uint8)
        wrap = np.concatenate([binary, binary[:, :1]], axis=1)
        transitions = np.sum(wrap[:, 1:] != wrap[:, :-1], axis=1)
        is_uniform = transitions <= 2

        uniform_map = np.empty(256, dtype=np.uint8)
        uniform_map[is_uniform] = np.arange(is_uniform.sum(), dtype=np.uint8)
        uniform_map[~is_uniform] = is_uniform.sum()
        n_bins = is_uniform.sum() + 1

        # Histogram only on masked pixels
        masked_lbp = lbp[mask > 0]
        if len(masked_lbp) == 0:
            hist = np.zeros(n_bins)
        else:
            mapped = uniform_map[masked_lbp]
            hist = np.bincount(mapped, minlength=n_bins).astype(np.float64)
            hist = hist / len(masked_lbp)

        # Giảm xuống 18 bins để gọn hơn
        hist_reduced = np.zeros(18)
        bins_per_group = len(hist) // 18
        for i in range(18):
            start = i * bins_per_group
            end = start + bins_per_group if i < 17 else len(hist)
            hist_reduced[i] = np.sum(hist[start:end])

        return hist_reduced

    def _extract_glcm(self, gray: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Gray Level Co-occurrence Matrix (GLCM)

        Ý tưởng:
        - Đếm số cặp pixel có giá trị (i, j) cách nhau distance d theo direction θ
        - Tạo ma trận đồng hiện mức xám
        - Tính các thống kê từ ma trận này

        4 thống kê phổ biến:
        - Contrast: độ tương phản cục bộ
        - Correlation: tương quan giữa pixel và neighbor
        - Energy: tính đồng nhất (texture uniform = cao)
        - Homogeneity: độ đồng đều (giá trị gần nhau = cao)

        Tính với 2 directions (0° và 90°) để robust hơn.
        """
        # Quantize về 16 levels để ma trận nhỏ hơn
        n_levels = 16
        gray_q = (gray // 16).astype(np.uint8)

        # 2 directions: horizontal (0°) và vertical (90°)
        directions = [(0, 1), (1, 0)]

        all_stats = []

        for dy, dx in directions:
            glcm = np.zeros((n_levels, n_levels), dtype=np.float64)
            count = 0

            h, w = gray_q.shape
            for i in range(max(0, -dy), min(h, h - dy)):
                for j in range(max(0, -dx), min(w, w - dx)):
                    if mask[i, j] > 0 and mask[i + dy, j + dx] > 0:
                        g1 = gray_q[i, j]
                        g2 = gray_q[i + dy, j + dx]
                        glcm[g1, g2] += 1
                        glcm[g2, g1] += 1  # Symmetric
                        count += 2

            if count > 0:
                glcm = glcm / count

            # Tính statistics
            contrast = 0
            correlation = 0
            energy = 0
            homogeneity = 0

            # Mean và std cho correlation
            mu_i = np.sum(np.arange(n_levels) * np.sum(glcm, axis=1))
            mu_j = np.sum(np.arange(n_levels) * np.sum(glcm, axis=0))
            std_i = np.sqrt(np.sum(((np.arange(n_levels) - mu_i) ** 2) * np.sum(glcm, axis=1)))
            std_j = np.sqrt(np.sum(((np.arange(n_levels) - mu_j) ** 2) * np.sum(glcm, axis=0)))

            for i in range(n_levels):
                for j in range(n_levels):
                    p = glcm[i, j]
                    contrast += ((i - j) ** 2) * p
                    energy += p ** 2
                    homogeneity += p / (1 + abs(i - j))
                    if std_i > 0 and std_j > 0:
                        correlation += ((i - mu_i) * (j - mu_j) * p) / (std_i * std_j)

            # Normalize
            contrast = min(contrast / (n_levels ** 2), 1.0)
            correlation = (correlation + 1) / 2  # Map [-1, 1] to [0, 1]
            # energy đã trong [0, 1]
            # homogeneity đã trong [0, 1]

            all_stats.extend([contrast, correlation, energy, homogeneity])

        return np.array(all_stats)

    def get_visualization(self, image: np.ndarray, mask: np.ndarray) -> dict:
        """Trả về data để visualize."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        parts = {
            'head': (0, w // 4),
            'body': (w // 4, 3 * w // 4),
            'tail': (3 * w // 4, w)
        }

        result = {
            'parts': {},
            'feature_vector': None
        }

        all_features = []

        for part_name, (x_start, x_end) in parts.items():
            part_mask = np.zeros((h, w), dtype=np.uint8)
            part_mask[:, x_start:x_end] = 1
            part_mask = part_mask & mask

            pixel_count = int(part_mask.sum())

            lbp_hist = self._extract_lbp(gray, part_mask)
            glcm_features = self._extract_glcm(gray, part_mask)

            part_features = np.concatenate([lbp_hist, glcm_features])
            all_features.append(part_features)

            result['parts'][part_name] = {
                'pixel_count': pixel_count,
                'lbp_histogram': lbp_hist.tolist(),
                'glcm': {
                    'contrast_h': float(glcm_features[0]),
                    'correlation_h': float(glcm_features[1]),
                    'energy_h': float(glcm_features[2]),
                    'homogeneity_h': float(glcm_features[3]),
                    'contrast_v': float(glcm_features[4]),
                    'correlation_v': float(glcm_features[5]),
                    'energy_v': float(glcm_features[6]),
                    'homogeneity_v': float(glcm_features[7])
                },
                'x_range': [x_start, x_end]
            }

        result['feature_vector'] = np.concatenate(all_features).tolist()

        return result
