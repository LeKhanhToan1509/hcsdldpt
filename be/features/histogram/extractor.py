"""
RGB Histogram Feature Extractor

Pipeline:
1. Chia ảnh thành 3 phần (đầu 25%, thân 50%, đuôi 25%)
2. Tính histogram RGB cho từng phần (16 bins/channel)
3. Normalize theo số pixel
4. Chuyển sang cumulative histogram (CDF) để robust với ánh sáng
5. Ghép thành vector 144 chiều (3 parts × 16 bins × 3 channels)
"""

import cv2
import numpy as np
from ..base import BaseFeatureExtractor


class HistogramExtractor(BaseFeatureExtractor):
    name = "histogram"
    description = "RGB Histogram 3 parts (Head 25% - Body 50% - Tail 25%)"
    dimension = 144  # 3 parts × 16 bins × 3 channels = 144

    def __init__(self, bins: int = 16, cumulative: bool = True):
        self.bins = bins
        self.cumulative = cumulative  # True = dùng CDF, robust hơn với ánh sáng

    def extract(self, image: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Trích xuất feature vector từ ảnh cá.

        Args:
            image: Ảnh BGR đã resize (256x128), cá nằm ngang
            mask: Binary mask của cá (1 = cá, 0 = nền)

        Returns:
            Feature vector 144 chiều
        """
        h, w = image.shape[:2]

        # ========== BƯỚC 1: Chia ảnh thành 3 phần ==========
        # Đầu: 0-25% (mắt, miệng, mang)
        # Thân: 25-75% (phần lớn nhất, màu chủ đạo)
        # Đuôi: 75-100% (vây đuôi)
        parts = {
            'head': (0, w // 4),           # 0 -> 25%
            'body': (w // 4, 3 * w // 4),  # 25% -> 75%
            'tail': (3 * w // 4, w)        # 75% -> 100%
        }

        all_hists = []

        for part_name, (x_start, x_end) in parts.items():
            # ========== BƯỚC 2: Tạo mask cho từng phần ==========
            # Chỉ lấy pixel thuộc cá trong vùng này
            part_mask = np.zeros((h, w), dtype=np.uint8)
            part_mask[:, x_start:x_end] = 1
            part_mask = part_mask & mask  # AND với mask cá

            pixel_count = part_mask.sum()

            if pixel_count > 0:
                # ========== BƯỚC 3: Tính histogram RGB ==========
                # OpenCV: BGR order, nên [2]=R, [1]=G, [0]=B
                # 16 bins: chia 256 mức màu thành 16 khoảng
                hist_r = cv2.calcHist([image], [2], part_mask, [self.bins], [0, 256]).flatten()
                hist_g = cv2.calcHist([image], [1], part_mask, [self.bins], [0, 256]).flatten()
                hist_b = cv2.calcHist([image], [0], part_mask, [self.bins], [0, 256]).flatten()

                # ========== BƯỚC 4: Normalize ==========
                # Chia cho số pixel để thành relative frequency (0-1)
                # Giúp so sánh được giữa các ảnh có kích thước khác nhau
                hist_r = hist_r / pixel_count
                hist_g = hist_g / pixel_count
                hist_b = hist_b / pixel_count

                # ========== BƯỚC 5: Cumulative Histogram (CDF) ==========
                # CDF giúp robust với thay đổi ánh sáng/filter
                # VD: [0.1, 0.2, 0.3] -> [0.1, 0.3, 0.6]
                # Giá trị cuối luôn = 1.0
                if self.cumulative:
                    hist_r = np.cumsum(hist_r)
                    hist_g = np.cumsum(hist_g)
                    hist_b = np.cumsum(hist_b)

                # Ghép R, G, B của phần này: 16 + 16 + 16 = 48 số
                part_hist = np.concatenate([hist_r, hist_g, hist_b])
            else:
                # Phần này không có pixel cá
                part_hist = np.zeros(self.bins * 3)

            all_hists.append(part_hist)

        # ========== BƯỚC 6: Ghép 3 phần ==========
        # head(48) + body(48) + tail(48) = 144 chiều
        return np.concatenate(all_hists)

    def get_visualization(self, image: np.ndarray, mask: np.ndarray) -> dict:
        """Trích xuất + trả về data để visualize trên frontend."""
        h, w = image.shape[:2]

        parts = {
            'head': (0, w // 4),
            'body': (w // 4, 3 * w // 4),
            'tail': (3 * w // 4, w)
        }

        result = {
            'parts': {},
            'feature_vector': None
        }

        all_hists = []

        for part_name, (x_start, x_end) in parts.items():
            part_mask = np.zeros((h, w), dtype=np.uint8)
            part_mask[:, x_start:x_end] = 1
            part_mask = part_mask & mask

            pixel_count = int(part_mask.sum())

            if pixel_count > 0:
                hist_r = cv2.calcHist([image], [2], part_mask, [self.bins], [0, 256]).flatten()
                hist_g = cv2.calcHist([image], [1], part_mask, [self.bins], [0, 256]).flatten()
                hist_b = cv2.calcHist([image], [0], part_mask, [self.bins], [0, 256]).flatten()

                hist_r = hist_r / pixel_count
                hist_g = hist_g / pixel_count
                hist_b = hist_b / pixel_count

                if self.cumulative:
                    hist_r = np.cumsum(hist_r)
                    hist_g = np.cumsum(hist_g)
                    hist_b = np.cumsum(hist_b)

                part_hist = np.concatenate([hist_r, hist_g, hist_b])
            else:
                hist_r = np.zeros(self.bins)
                hist_g = np.zeros(self.bins)
                hist_b = np.zeros(self.bins)
                part_hist = np.zeros(self.bins * 3)

            all_hists.append(part_hist)

            result['parts'][part_name] = {
                'r': hist_r.tolist(),
                'g': hist_g.tolist(),
                'b': hist_b.tolist(),
                'pixel_count': pixel_count,
                'x_range': [x_start, x_end]
            }

        result['feature_vector'] = np.concatenate(all_hists).tolist()
        result['cumulative'] = self.cumulative

        return result
