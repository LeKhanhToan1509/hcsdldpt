"""
HOG (Histogram of Oriented Gradients) Feature Extractor

HOG là phương pháp trích xuất đặc trưng dựa trên gradient (cạnh, hướng).
Rất hiệu quả cho việc bắt các pattern như sọc, vây, cạnh của cá.

Pipeline:
1. Chuyển ảnh sang grayscale
2. Tính gradient (Gx, Gy) bằng Sobel
3. Tính magnitude và orientation của gradient
4. Chia ảnh thành cells, mỗi cell tính histogram của orientations
5. Normalize theo blocks để robust với ánh sáng
"""

import cv2
import numpy as np
from ..base import BaseFeatureExtractor


class HOGExtractor(BaseFeatureExtractor):
    name = "hog"
    description = "HOG (Histogram of Oriented Gradients) - edge & pattern detector"
    dimension = 108  # 3 parts × 36 (4 cells × 9 bins)

    def __init__(self, n_bins: int = 9, cell_size: int = 32):
        self.n_bins = n_bins  # Số bins cho orientation (0-180°)
        self.cell_size = cell_size  # Kích thước cell

    def extract(self, image: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Trích xuất HOG features từ ảnh cá.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float64)
        h, w = gray.shape

        # ========== BƯỚC 1: TÍNH GRADIENT ==========
        # Sobel filters để tính đạo hàm theo x và y
        gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)  # Gradient theo x
        gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)  # Gradient theo y

        # ========== BƯỚC 2: TÍNH MAGNITUDE VÀ ORIENTATION ==========
        # Magnitude = sqrt(gx² + gy²)
        magnitude = np.sqrt(gx**2 + gy**2)

        # Orientation = arctan(gy / gx), chuyển về độ [0, 180)
        # Dùng unsigned orientation (0-180) thay vì signed (0-360)
        orientation = np.arctan2(gy, gx) * 180 / np.pi
        orientation = np.abs(orientation)  # Map về [0, 180]
        orientation[orientation >= 180] = 0

        # Apply mask
        magnitude = magnitude * mask
        orientation = orientation * mask

        # ========== BƯỚC 3: CHIA 3 PHẦN VÀ TÍNH HOG ==========
        parts = {
            'head': (0, w // 4),
            'body': (w // 4, 3 * w // 4),
            'tail': (3 * w // 4, w)
        }

        all_features = []

        for part_name, (x_start, x_end) in parts.items():
            part_mag = magnitude[:, x_start:x_end]
            part_ori = orientation[:, x_start:x_end]
            part_mask = mask[:, x_start:x_end]

            part_hog = self._compute_hog_cells(part_mag, part_ori, part_mask)
            all_features.append(part_hog)

        return np.concatenate(all_features)

    def _compute_hog_cells(self, magnitude: np.ndarray, orientation: np.ndarray,
                           mask: np.ndarray) -> np.ndarray:
        """
        Tính HOG histogram cho một phần của ảnh.
        Chia thành cells và tính histogram orientation cho mỗi cell.
        """
        h, w = magnitude.shape

        # Chia thành 2x2 = 4 cells
        cell_h = h // 2
        cell_w = w // 2

        histograms = []
        bin_width = 180 / self.n_bins  # Mỗi bin bao nhiêu độ

        for i in range(2):
            for j in range(2):
                # Vùng cell
                y_start, y_end = i * cell_h, (i + 1) * cell_h
                x_start, x_end = j * cell_w, (j + 1) * cell_w

                cell_mag = magnitude[y_start:y_end, x_start:x_end]
                cell_ori = orientation[y_start:y_end, x_start:x_end]
                cell_mask = mask[y_start:y_end, x_start:x_end]

                # Tính histogram với weighted voting
                hist = np.zeros(self.n_bins)

                for y in range(cell_mag.shape[0]):
                    for x in range(cell_mag.shape[1]):
                        if cell_mask[y, x] > 0:
                            mag = cell_mag[y, x]
                            ori = cell_ori[y, x]

                            # Tìm bin và vote với magnitude làm weight
                            bin_idx = int(ori / bin_width) % self.n_bins
                            hist[bin_idx] += mag

                # Normalize histogram (L2 norm)
                norm = np.linalg.norm(hist) + 1e-8
                hist = hist / norm

                histograms.append(hist)

        # Block normalization (normalize cả 4 cells cùng nhau)
        block_hist = np.concatenate(histograms)
        block_norm = np.linalg.norm(block_hist) + 1e-8
        block_hist = block_hist / block_norm

        return block_hist

    def get_visualization(self, image: np.ndarray, mask: np.ndarray) -> dict:
        """Trả về data để visualize."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float64)
        h, w = gray.shape

        gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)

        magnitude = np.sqrt(gx**2 + gy**2)
        orientation = np.arctan2(gy, gx) * 180 / np.pi
        orientation = np.abs(orientation)
        orientation[orientation >= 180] = 0

        magnitude = magnitude * mask

        parts = {
            'head': (0, w // 4),
            'body': (w // 4, 3 * w // 4),
            'tail': (3 * w // 4, w)
        }

        result = {
            'parts': {},
            'feature_vector': [],
            'gradient_stats': {
                'mean_magnitude': float(np.mean(magnitude[mask > 0])),
                'max_magnitude': float(np.max(magnitude)),
            }
        }

        all_features = []

        for part_name, (x_start, x_end) in parts.items():
            part_mag = magnitude[:, x_start:x_end]
            part_ori = orientation[:, x_start:x_end]
            part_mask = mask[:, x_start:x_end]

            part_hog = self._compute_hog_cells(part_mag, part_ori, part_mask)
            all_features.append(part_hog)

            # Tính orientation histogram cho visualization
            ori_hist = np.zeros(self.n_bins)
            bin_width = 180 / self.n_bins

            for y in range(part_mag.shape[0]):
                for x in range(part_mag.shape[1]):
                    if part_mask[y, x] > 0:
                        bin_idx = int(part_ori[y, x] / bin_width) % self.n_bins
                        ori_hist[bin_idx] += part_mag[y, x]

            # Normalize
            ori_hist = ori_hist / (np.sum(ori_hist) + 1e-8)

            result['parts'][part_name] = {
                'orientation_histogram': ori_hist.tolist(),
                'mean_magnitude': float(np.mean(part_mag[part_mask > 0])) if np.any(part_mask > 0) else 0,
                'dominant_orientation': float(np.argmax(ori_hist) * bin_width + bin_width/2),
                'x_range': [x_start, x_end]
            }

        result['feature_vector'] = np.concatenate(all_features).tolist()

        return result
