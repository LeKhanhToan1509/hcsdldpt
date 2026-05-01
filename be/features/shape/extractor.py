"""
Shape Feature Extractor

Trích xuất đặc trưng hình dạng từ contour cá:
1. Hu Moments (7 giá trị) - bất biến rotation/scale/translation
2. Geometric Features (8 giá trị) - tỉ lệ hình học
3. Fourier Descriptors (16 giá trị) - mô tả contour bằng tần số

Tổng: 31 chiều
"""

import cv2
import numpy as np
from ..base import BaseFeatureExtractor


class ShapeExtractor(BaseFeatureExtractor):
    name = "shape"
    description = "Shape Features (Hu Moments + Geometry + Fourier Descriptors)"
    dimension = 31  # 7 + 8 + 16

    def __init__(self, n_fourier: int = 16):
        self.n_fourier = n_fourier

    def extract(self, image: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Trích xuất shape features từ mask cá.

        Args:
            image: Ảnh BGR (không dùng, chỉ để tương thích interface)
            mask: Binary mask của cá

        Returns:
            Feature vector 31 chiều
        """
        # Tìm contour từ mask
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return np.zeros(self.dimension)

        contour = max(contours, key=cv2.contourArea)

        # ========== 1. HU MOMENTS (7 giá trị) ==========
        hu_moments = self._extract_hu_moments(mask)

        # ========== 2. GEOMETRIC FEATURES (8 giá trị) ==========
        geo_features = self._extract_geometric(contour, mask)

        # ========== 3. FOURIER DESCRIPTORS (16 giá trị) ==========
        fourier_desc = self._extract_fourier_descriptors(contour)

        return np.concatenate([hu_moments, geo_features, fourier_desc])

    def _extract_hu_moments(self, mask: np.ndarray) -> np.ndarray:
        """
        Hu Moments - 7 giá trị bất biến với:
        - Translation (dịch chuyển)
        - Scale (tỉ lệ)
        - Rotation (xoay)

        Dùng log transform để giảm range giá trị.
        """
        moments = cv2.moments(mask)
        hu = cv2.HuMoments(moments).flatten()

        # Log transform: sign(h) * log10(|h| + 1e-10)
        hu_log = np.sign(hu) * np.log10(np.abs(hu) + 1e-10)

        # Normalize về [-1, 1]
        hu_norm = hu_log / 10.0
        hu_norm = np.clip(hu_norm, -1, 1)

        return hu_norm

    def _extract_geometric(self, contour: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Geometric Features - 8 giá trị mô tả tỉ lệ hình học:

        1. Aspect Ratio: tỉ lệ dài/rộng
        2. Extent: tỉ lệ diện tích / bounding box
        3. Solidity: tỉ lệ diện tích / convex hull
        4. Circularity: độ tròn (4π × area / perimeter²)
        5. Convexity: tỉ lệ chu vi convex hull / chu vi contour
        6. Compactness: perimeter² / area
        7. Rectangularity: diện tích / diện tích min area rect
        8. Elongation: tỉ lệ trục chính / trục phụ (từ ellipse fit)
        """
        area = cv2.contourArea(contour)
        perimeter = cv2.arcLength(contour, True)

        if area < 10 or perimeter < 10:
            return np.zeros(8)

        # Bounding box
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = float(w) / h if h > 0 else 0

        # Extent
        rect_area = w * h
        extent = float(area) / rect_area if rect_area > 0 else 0

        # Solidity (convex hull)
        hull = cv2.convexHull(contour)
        hull_area = cv2.contourArea(hull)
        solidity = float(area) / hull_area if hull_area > 0 else 0

        # Circularity
        circularity = 4 * np.pi * area / (perimeter ** 2) if perimeter > 0 else 0

        # Convexity
        hull_perimeter = cv2.arcLength(hull, True)
        convexity = hull_perimeter / perimeter if perimeter > 0 else 0

        # Compactness (normalized)
        compactness = (perimeter ** 2) / (4 * np.pi * area) if area > 0 else 0
        compactness = min(compactness / 10.0, 1.0)  # Normalize

        # Rectangularity (min area rect)
        min_rect = cv2.minAreaRect(contour)
        min_rect_area = min_rect[1][0] * min_rect[1][1]
        rectangularity = float(area) / min_rect_area if min_rect_area > 0 else 0

        # Elongation (từ fitted ellipse)
        if len(contour) >= 5:
            ellipse = cv2.fitEllipse(contour)
            axes = ellipse[1]
            elongation = min(axes) / max(axes) if max(axes) > 0 else 0
        else:
            elongation = 0

        return np.array([
            aspect_ratio / 5.0,  # Normalize (cá thường dài hơn cao)
            extent,
            solidity,
            circularity,
            convexity,
            compactness,
            rectangularity,
            elongation
        ])

    def _extract_fourier_descriptors(self, contour: np.ndarray) -> np.ndarray:
        """
        Fourier Descriptors - mô tả contour bằng tần số.

        Ý tưởng:
        - Coi contour như tín hiệu 1D (x + j*y)
        - FFT để chuyển sang miền tần số
        - Các tần số thấp = hình dạng tổng thể
        - Các tần số cao = chi tiết nhỏ

        Chuẩn hóa:
        - Bỏ DC component (vị trí)
        - Chia cho |F[1]| (scale)
        - Lấy magnitude (rotation invariant)
        """
        # Resample contour về số điểm cố định
        contour_points = contour.reshape(-1, 2)
        n_points = len(contour_points)

        if n_points < self.n_fourier * 2:
            return np.zeros(self.n_fourier)

        # Chuyển sang complex: z = x + j*y
        z = contour_points[:, 0] + 1j * contour_points[:, 1]

        # FFT
        fft = np.fft.fft(z)

        # Chuẩn hóa
        # Bỏ DC (F[0]) - vị trí
        # Chia cho |F[1]| - scale
        if np.abs(fft[1]) > 1e-10:
            fft_norm = fft / np.abs(fft[1])
        else:
            fft_norm = fft

        # Lấy magnitude của n_fourier/2 tần số thấp từ mỗi phía
        half = self.n_fourier // 2
        low_freq = np.abs(fft_norm[1:half+1])  # Tần số dương
        high_freq = np.abs(fft_norm[-half:])   # Tần số âm

        descriptors = np.concatenate([low_freq, high_freq])

        # Normalize về [0, 1]
        max_val = np.max(descriptors)
        if max_val > 1e-10:
            descriptors = descriptors / max_val

        return descriptors

    def get_visualization(self, image: np.ndarray, mask: np.ndarray) -> dict:
        """Trả về data để visualize trên frontend."""
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return {'error': 'No contour found'}

        contour = max(contours, key=cv2.contourArea)

        hu = self._extract_hu_moments(mask)
        geo = self._extract_geometric(contour, mask)
        fourier = self._extract_fourier_descriptors(contour)

        # Tính thêm raw values để hiển thị
        area = cv2.contourArea(contour)
        perimeter = cv2.arcLength(contour, True)
        x, y, w, h = cv2.boundingRect(contour)

        return {
            'hu_moments': hu.tolist(),
            'geometric': {
                'aspect_ratio': geo[0] * 5.0,
                'extent': geo[1],
                'solidity': geo[2],
                'circularity': geo[3],
                'convexity': geo[4],
                'compactness': geo[5] * 10.0,
                'rectangularity': geo[6],
                'elongation': geo[7]
            },
            'fourier_descriptors': fourier.tolist(),
            'raw': {
                'area': int(area),
                'perimeter': float(perimeter),
                'bounding_box': [x, y, w, h]
            },
            'feature_vector': np.concatenate([hu, geo, fourier]).tolist()
        }
