"""
API Demo các bước tiền xử lý ảnh cá

Trả về ảnh base64 cho từng bước để người dùng trực quan hóa pipeline
"""

import base64
import cv2
import numpy as np
from fastapi import APIRouter, UploadFile, File

from preprocess import remove_background, get_contour, find_main_axis_pca, preprocess

router = APIRouter()


def img_to_base64(img):
    _, buffer = cv2.imencode('.jpg', img)
    return base64.b64encode(buffer).decode('utf-8')


def mask_to_base64(mask):
    mask_vis = (mask * 255).astype(np.uint8)
    mask_color = cv2.cvtColor(mask_vis, cv2.COLOR_GRAY2BGR)
    return img_to_base64(mask_color)


def _extract_feature_steps(image, mask, feature_type, to_base64):
    """Tạo các bước trích xuất feature tùy theo loại."""
    steps = []
    h, w = image.shape[:2]

    parts_config = {
        'Head': (0, w // 4),
        'Body': (w // 4, 3 * w // 4),
        'Tail': (3 * w // 4, w)
    }

    if feature_type == "histogram":
        steps.extend(_histogram_steps(image, mask, parts_config, to_base64))
    elif feature_type == "shape":
        steps.extend(_shape_steps(image, mask, to_base64))
    elif feature_type == "texture":
        steps.extend(_texture_steps(image, mask, parts_config, to_base64))
    elif feature_type == "color_moments":
        steps.extend(_color_moments_steps(image, mask, parts_config, to_base64))
    elif feature_type == "hog":
        steps.extend(_hog_steps(image, mask, parts_config, to_base64))
    else:
        steps.extend(_histogram_steps(image, mask, parts_config, to_base64))

    return steps


def _histogram_steps(image, mask, parts_config, to_base64):
    """Các bước trích xuất Histogram RGB."""
    steps = []
    bins = 16
    h, w = image.shape[:2]

    histogram_data = {}
    all_cdf_hists = []

    for part_name, (x_start, x_end) in parts_config.items():
        part_mask = np.zeros((h, w), dtype=np.uint8)
        part_mask[:, x_start:x_end] = 1
        part_mask = part_mask & mask
        pixel_count = int(part_mask.sum())

        if pixel_count > 0:
            hist_r = cv2.calcHist([image], [2], part_mask, [bins], [0, 256]).flatten() / pixel_count
            hist_g = cv2.calcHist([image], [1], part_mask, [bins], [0, 256]).flatten() / pixel_count
            hist_b = cv2.calcHist([image], [0], part_mask, [bins], [0, 256]).flatten() / pixel_count
            cdf_r, cdf_g, cdf_b = np.cumsum(hist_r), np.cumsum(hist_g), np.cumsum(hist_b)
            histogram_data[part_name] = {
                'pixel_count': pixel_count,
                'raw': {'R': hist_r.tolist(), 'G': hist_g.tolist(), 'B': hist_b.tolist()},
                'cdf': {'R': cdf_r.tolist(), 'G': cdf_g.tolist(), 'B': cdf_b.tolist()}
            }
            all_cdf_hists.extend([cdf_r, cdf_g, cdf_b])
        else:
            histogram_data[part_name] = {'pixel_count': 0, 'raw': {'R': [0]*bins, 'G': [0]*bins, 'B': [0]*bins}, 'cdf': {'R': [0]*bins, 'G': [0]*bins, 'B': [0]*bins}}
            all_cdf_hists.extend([np.zeros(bins)]*3)

    def draw_hist(hist_data, title):
        img = np.ones((150, 200, 3), dtype=np.uint8) * 255
        colors = {'R': (0, 0, 255), 'G': (0, 200, 0), 'B': (255, 0, 0)}
        max_val = max(max(hist_data['R']), max(hist_data['G']), max(hist_data['B']), 0.001)
        for i, (ch, color) in enumerate(colors.items()):
            for j, val in enumerate(hist_data[ch]):
                x = 10 + j * 11
                ht = int((val / max_val) * 100)
                cv2.rectangle(img, (x + i*3, 140 - ht), (x + i*3 + 2, 140), color, -1)
        cv2.putText(img, title, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        return img

    combined_hist = np.hstack([draw_hist(histogram_data[p]['raw'], p) for p in ['Head', 'Body', 'Tail']])
    steps.append({
        "step": 8, "title": "Tính Histogram RGB",
        "description": "Đếm số pixel theo giá trị màu R, G, B cho mỗi phần. 16 bins/channel, normalize theo số pixel.",
        "image": to_base64(combined_hist),
        "details": {"Bins": "16/channel", "Head pixels": str(histogram_data['Head']['pixel_count']), "Body pixels": str(histogram_data['Body']['pixel_count']), "Tail pixels": str(histogram_data['Tail']['pixel_count'])}
    })

    combined_cdf = np.hstack([draw_hist(histogram_data[p]['cdf'], f"{p} CDF") for p in ['Head', 'Body', 'Tail']])
    steps.append({
        "step": 9, "title": "Cumulative Histogram (CDF)",
        "description": "Cộng dồn histogram để robust với thay đổi ánh sáng. CDF[i] = sum(hist[0:i]).",
        "image": to_base64(combined_cdf),
        "details": {"Công thức": "CDF[i] = cumsum(hist)", "Giá trị cuối": "1.0"}
    })

    final_vector = np.concatenate(all_cdf_hists)
    vec_img = np.ones((100, 400, 3), dtype=np.uint8) * 255
    for i, val in enumerate(final_vector):
        x = int(i * 400 / len(final_vector))
        ht = int(val * 80)
        color = (66, 133, 244) if i < 48 else (52, 168, 83) if i < 96 else (251, 188, 5)
        cv2.line(vec_img, (x, 90), (x, 90 - ht), color, 2)
    cv2.putText(vec_img, "Head", (10, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (66, 133, 244), 1)
    cv2.putText(vec_img, "Body", (150, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (52, 168, 83), 1)
    cv2.putText(vec_img, "Tail", (290, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (251, 188, 5), 1)
    steps.append({
        "step": 10, "title": "Feature Vector (144D)",
        "description": "Ghép CDF 3 phần: Head(48) + Body(48) + Tail(48) = 144 chiều.",
        "image": to_base64(vec_img),
        "details": {"Dimension": "144", "Structure": "3 parts × 3 channels × 16 bins"}
    })
    return steps


def _shape_steps(image, mask, to_base64):
    """Các bước trích xuất Shape features."""
    steps = []
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return steps
    contour = max(contours, key=cv2.contourArea)

    # Step 1: Hu Moments
    moments = cv2.moments(mask)
    hu = cv2.HuMoments(moments).flatten()
    hu_log = np.sign(hu) * np.log10(np.abs(hu) + 1e-10)
    hu_norm = np.clip(hu_log / 10.0, -1, 1)

    hu_img = np.ones((150, 300, 3), dtype=np.uint8) * 255
    for i, val in enumerate(hu_norm):
        x = 30 + i * 35
        ht = int(abs(val) * 60)
        color = (52, 168, 83) if val >= 0 else (234, 67, 53)
        y_base = 100
        if val >= 0:
            cv2.rectangle(hu_img, (x, y_base - ht), (x + 25, y_base), color, -1)
        else:
            cv2.rectangle(hu_img, (x, y_base), (x + 25, y_base + ht), color, -1)
        cv2.putText(hu_img, f"h{i+1}", (x+5, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0,0,0), 1)
    cv2.line(hu_img, (20, 100), (280, 100), (100, 100, 100), 1)
    cv2.putText(hu_img, "Hu Moments (7 values)", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)

    steps.append({
        "step": 8, "title": "Hu Moments (7D)",
        "description": "7 moment bất biến với translation, scale, rotation. Dùng log transform để giảm range.",
        "image": to_base64(hu_img),
        "details": {"Bất biến": "Translation, Scale, Rotation", "Transform": "log10(|h|)"}
    })

    # Step 2: Geometric features
    area = cv2.contourArea(contour)
    perimeter = cv2.arcLength(contour, True)
    x, y, bw, bh = cv2.boundingRect(contour)
    hull = cv2.convexHull(contour)
    hull_area = cv2.contourArea(hull)

    geo_names = ["Aspect", "Extent", "Solidity", "Circular", "Convex", "Compact", "Rect", "Elong"]
    geo_vals = [
        bw/bh if bh > 0 else 0,
        area/(bw*bh) if bw*bh > 0 else 0,
        area/hull_area if hull_area > 0 else 0,
        4*np.pi*area/(perimeter**2) if perimeter > 0 else 0,
        cv2.arcLength(hull, True)/perimeter if perimeter > 0 else 0,
        min((perimeter**2)/(4*np.pi*area)/10, 1) if area > 0 else 0,
        area/(cv2.minAreaRect(contour)[1][0]*cv2.minAreaRect(contour)[1][1]) if cv2.minAreaRect(contour)[1][0]*cv2.minAreaRect(contour)[1][1] > 0 else 0,
        min(cv2.fitEllipse(contour)[1])/max(cv2.fitEllipse(contour)[1]) if len(contour) >= 5 else 0
    ]

    geo_img = np.ones((150, 350, 3), dtype=np.uint8) * 255
    for i, (name, val) in enumerate(zip(geo_names, geo_vals)):
        x_pos = 20 + (i % 4) * 80
        y_pos = 50 if i < 4 else 110
        cv2.putText(geo_img, name, (x_pos, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (100,100,100), 1)
        cv2.putText(geo_img, f"{val:.3f}", (x_pos, y_pos + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,0,0), 1)
    cv2.putText(geo_img, "Geometric Features (8 values)", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)

    steps.append({
        "step": 9, "title": "Geometric Features (8D)",
        "description": "8 tỉ lệ hình học: aspect ratio, extent, solidity, circularity, convexity, compactness, rectangularity, elongation.",
        "image": to_base64(geo_img),
        "details": {"Area": f"{int(area)} px²", "Perimeter": f"{perimeter:.1f} px"}
    })

    # Step 3: Fourier Descriptors
    n_fourier = 16
    pts = contour.reshape(-1, 2)
    z = pts[:, 0] + 1j * pts[:, 1]
    fft = np.fft.fft(z)
    if np.abs(fft[1]) > 1e-10:
        fft_norm = fft / np.abs(fft[1])
    else:
        fft_norm = fft
    half = n_fourier // 2
    fd = np.concatenate([np.abs(fft_norm[1:half+1]), np.abs(fft_norm[-half:])])
    fd = fd / (np.max(fd) + 1e-10)

    fd_img = np.ones((150, 300, 3), dtype=np.uint8) * 255
    for i, val in enumerate(fd):
        x_pos = 20 + i * 17
        ht = int(val * 100)
        cv2.rectangle(fd_img, (x_pos, 130 - ht), (x_pos + 12, 130), (66, 133, 244), -1)
    cv2.putText(fd_img, "Fourier Descriptors (16 values)", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)

    steps.append({
        "step": 10, "title": "Fourier Descriptors (16D)",
        "description": "Mô tả contour bằng tần số. Tần số thấp = hình tổng thể, tần số cao = chi tiết.",
        "image": to_base64(fd_img),
        "details": {"Total dimension": "31 (7 + 8 + 16)", "Invariant": "Scale, Rotation"}
    })
    return steps


def _texture_steps(image, mask, parts_config, to_base64):
    """Các bước trích xuất Texture features."""
    steps = []
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    # Step 1: LBP
    lbp = np.zeros((h, w), dtype=np.uint8)
    offsets = [(-1,-1),(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1)]
    for i in range(1, h-1):
        for j in range(1, w-1):
            center = gray[i, j]
            code = 0
            for k, (di, dj) in enumerate(offsets):
                if gray[i+di, j+dj] >= center:
                    code |= (1 << k)
            lbp[i, j] = code

    lbp_vis = cv2.applyColorMap(lbp, cv2.COLORMAP_JET)
    lbp_vis[mask == 0] = [255, 255, 255]

    steps.append({
        "step": 8, "title": "Local Binary Pattern (LBP)",
        "description": "So sánh mỗi pixel với 8 neighbors, tạo mã 8-bit. Mô tả texture cục bộ như vảy, sọc.",
        "image": to_base64(lbp_vis),
        "details": {"Radius": "1 pixel", "Points": "8 neighbors"}
    })

    # Step 2: GLCM visualization
    n_levels = 16
    gray_q = (gray // 16).astype(np.uint8)
    glcm = np.zeros((n_levels, n_levels), dtype=np.float64)

    for i in range(h-1):
        for j in range(w-1):
            if mask[i,j] > 0 and mask[i,j+1] > 0:
                g1, g2 = gray_q[i,j], gray_q[i,j+1]
                glcm[g1, g2] += 1
                glcm[g2, g1] += 1

    glcm = glcm / (glcm.sum() + 1e-10)
    glcm_vis = (glcm / (glcm.max() + 1e-10) * 255).astype(np.uint8)
    glcm_vis = cv2.resize(glcm_vis, (150, 150), interpolation=cv2.INTER_NEAREST)
    glcm_vis = cv2.applyColorMap(glcm_vis, cv2.COLORMAP_HOT)

    contrast = sum((i-j)**2 * glcm[i,j] for i in range(n_levels) for j in range(n_levels))
    energy = sum(glcm[i,j]**2 for i in range(n_levels) for j in range(n_levels))

    steps.append({
        "step": 9, "title": "GLCM (Gray Level Co-occurrence)",
        "description": "Ma trận đồng hiện mức xám. Đếm cặp pixel liền kề có giá trị (i,j).",
        "image": to_base64(glcm_vis),
        "details": {"Contrast": f"{contrast:.4f}", "Energy": f"{energy:.4f}", "Levels": "16"}
    })

    # Step 3: Feature vector
    vec_img = np.ones((100, 400, 3), dtype=np.uint8) * 255
    cv2.putText(vec_img, "Texture Vector: 78D", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,0), 1)
    cv2.putText(vec_img, "= 3 parts x (18 LBP bins + 8 GLCM stats)", (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100,100,100), 1)
    cv2.putText(vec_img, "Head: 0-25 | Body: 26-51 | Tail: 52-77", (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (66, 133, 244), 1)

    steps.append({
        "step": 10, "title": "Feature Vector (78D)",
        "description": "Ghép LBP histogram (18 bins) + GLCM stats (8 values) cho 3 phần.",
        "image": to_base64(vec_img),
        "details": {"Dimension": "78", "Structure": "3 parts × 26 features"}
    })
    return steps


def _color_moments_steps(image, mask, parts_config, to_base64):
    """Các bước trích xuất Color Moments."""
    from scipy import stats
    steps = []
    h, w = image.shape[:2]

    moments_data = {}
    for part_name, (x_start, x_end) in parts_config.items():
        part_mask = np.zeros((h, w), dtype=np.uint8)
        part_mask[:, x_start:x_end] = 1
        part_mask = part_mask & mask
        pixels = image[part_mask > 0]

        moments_data[part_name] = {}
        if len(pixels) > 10:
            for ch_name, ch_idx in [('R', 2), ('G', 1), ('B', 0)]:
                vals = pixels[:, ch_idx].astype(np.float64) / 255.0
                moments_data[part_name][ch_name] = {
                    'mean': np.mean(vals),
                    'std': np.std(vals),
                    'skew': stats.skew(vals) if np.std(vals) > 1e-10 else 0
                }
        else:
            for ch_name in ['R', 'G', 'B']:
                moments_data[part_name][ch_name] = {'mean': 0, 'std': 0, 'skew': 0}

    # Step 1: Mean
    mean_img = np.ones((150, 350, 3), dtype=np.uint8) * 255
    cv2.putText(mean_img, "Mean (Moment 1) - Average Color", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)
    for i, part in enumerate(['Head', 'Body', 'Tail']):
        x_pos = 30 + i * 110
        r, g, b = [int(moments_data[part][c]['mean'] * 255) for c in ['R', 'G', 'B']]
        cv2.rectangle(mean_img, (x_pos, 40), (x_pos + 80, 90), (b, g, r), -1)
        cv2.rectangle(mean_img, (x_pos, 40), (x_pos + 80, 90), (0, 0, 0), 1)
        cv2.putText(mean_img, part, (x_pos + 20, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,0,0), 1)
        cv2.putText(mean_img, f"R:{moments_data[part]['R']['mean']:.2f}", (x_pos, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0,0,200), 1)

    steps.append({
        "step": 8, "title": "Moment 1: Mean",
        "description": "Màu trung bình của mỗi phần. Cho biết tông màu chủ đạo của đầu, thân, đuôi.",
        "image": to_base64(mean_img),
        "details": {"Formula": "μ = E[X]", "Range": "[0, 1]"}
    })

    # Step 2: Std
    std_img = np.ones((150, 350, 3), dtype=np.uint8) * 255
    cv2.putText(std_img, "Std (Moment 2) - Color Variance", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)
    colors = {'R': (0,0,255), 'G': (0,200,0), 'B': (255,0,0)}
    for i, part in enumerate(['Head', 'Body', 'Tail']):
        x_base = 30 + i * 110
        for j, (ch, color) in enumerate(colors.items()):
            std_val = moments_data[part][ch]['std']
            bar_h = int(std_val * 200)
            cv2.rectangle(std_img, (x_base + j*25, 120-bar_h), (x_base + j*25 + 20, 120), color, -1)
        cv2.putText(std_img, part, (x_base + 20, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,0,0), 1)

    steps.append({
        "step": 9, "title": "Moment 2: Standard Deviation",
        "description": "Độ phân tán màu. Std cao = màu đa dạng (sọc, vây). Std thấp = màu đồng nhất.",
        "image": to_base64(std_img),
        "details": {"Formula": "σ = sqrt(E[(X-μ)²])", "High std": "Varied colors"}
    })

    # Step 3: Vector
    vec_img = np.ones((100, 400, 3), dtype=np.uint8) * 255
    cv2.putText(vec_img, "Color Moments Vector: 27D", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,0), 1)
    cv2.putText(vec_img, "= 3 parts x 3 channels x 3 moments", (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100,100,100), 1)
    cv2.putText(vec_img, "Compact: 27D vs Histogram 144D", (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (52, 168, 83), 1)

    steps.append({
        "step": 10, "title": "Feature Vector (27D)",
        "description": "Compact hơn histogram. 3 parts × 3 channels (RGB) × 3 moments (mean, std, skew).",
        "image": to_base64(vec_img),
        "details": {"Dimension": "27", "vs Histogram": "5x smaller"}
    })
    return steps


def _hog_steps(image, mask, parts_config, to_base64):
    """Các bước trích xuất HOG features."""
    steps = []
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float64)

    # Step 1: Gradient
    gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    magnitude = np.sqrt(gx**2 + gy**2)
    orientation = np.abs(np.arctan2(gy, gx) * 180 / np.pi)
    orientation[orientation >= 180] = 0

    mag_vis = (magnitude / (magnitude.max() + 1e-10) * 255).astype(np.uint8)
    mag_vis = cv2.applyColorMap(mag_vis, cv2.COLORMAP_JET)
    mag_vis[mask == 0] = [255, 255, 255]

    steps.append({
        "step": 8, "title": "Gradient (Sobel)",
        "description": "Tính đạo hàm Gx, Gy bằng Sobel filter. Magnitude = sqrt(Gx² + Gy²) cho thấy cạnh, sọc.",
        "image": to_base64(mag_vis),
        "details": {"Filter": "Sobel 3x3", "Edges": "High magnitude"}
    })

    # Step 2: Orientation
    ori_vis = (orientation / 180 * 255).astype(np.uint8)
    ori_vis = cv2.applyColorMap(ori_vis, cv2.COLORMAP_HSV)
    ori_vis[mask == 0] = [255, 255, 255]

    steps.append({
        "step": 9, "title": "Gradient Orientation",
        "description": "Hướng của gradient (0-180°). Màu khác nhau = hướng khác nhau. Dùng để detect pattern.",
        "image": to_base64(ori_vis),
        "details": {"Range": "0° - 180° (unsigned)", "Bins": "9 orientations"}
    })

    # Step 3: HOG visualization
    vec_img = np.ones((100, 400, 3), dtype=np.uint8) * 255
    cv2.putText(vec_img, "HOG Vector: 108D", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,0), 1)
    cv2.putText(vec_img, "= 3 parts x 4 cells x 9 orientation bins", (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100,100,100), 1)
    cv2.putText(vec_img, "Best for: stripes, fins, edges", (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (234, 67, 53), 1)

    steps.append({
        "step": 10, "title": "Feature Vector (108D)",
        "description": "Histogram of Oriented Gradients. Chia mỗi phần thành 2x2 cells, mỗi cell có 9 bins.",
        "image": to_base64(vec_img),
        "details": {"Dimension": "108", "Structure": "3 parts × 4 cells × 9 bins"}
    })
    return steps


@router.post("/demo")
async def preprocess_demo(file: UploadFile = File(...), feature_type: str = "histogram"):
    """
    Demo từng bước tiền xử lý ảnh cá

    Args:
        file: Ảnh upload
        feature_type: Loại feature (histogram, shape, texture, color_moments, hog)

    Returns các bước:
    1. Ảnh gốc
    2. Tách nền (GrabCut)
    3. Tìm contour
    4. Trục chính (PCA)
    5. Crop
    6. Xoay
    7. Resize cuối cùng
    8+. Trích xuất feature (tùy loại)
    """
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image is None:
        return {"error": "Không thể đọc ảnh"}

    steps = []

    # BƯỚC 1: Ảnh gốc
    steps.append({
        "step": 1,
        "title": "Ảnh gốc",
        "description": "Ảnh cá được upload lên, có thể ở bất kỳ góc độ và có nền phức tạp.",
        "image": img_to_base64(image),
        "details": {
            "Kích thước": f"{image.shape[1]} x {image.shape[0]} pixels",
            "Channels": str(image.shape[2]) if len(image.shape) > 2 else "1"
        }
    })

    # BƯỚC 2: Tách nền bằng GrabCut
    mask = remove_background(image)

    # Tạo ảnh overlay để visualize mask
    overlay = image.copy()
    overlay[mask == 0] = [0, 0, 0]  # Nền đen

    # Tạo ảnh với viền mask
    mask_edge = cv2.Canny((mask * 255).astype(np.uint8), 100, 200)
    vis_grabcut = image.copy()
    vis_grabcut[mask_edge > 0] = [0, 255, 0]  # Viền xanh

    steps.append({
        "step": 2,
        "title": "Tách nền (GrabCut)",
        "description": "Thuật toán GrabCut phân tách ảnh thành vùng nền (đen) và vùng cá (giữ nguyên). Sử dụng mô hình xác suất Gaussian Mixture Model để phân loại pixel.",
        "image": img_to_base64(overlay),
        "mask": mask_to_base64(mask),
        "details": {
            "Thuật toán": "GrabCut với GMM",
            "Số iterations": "2",
            "Pixels cá": str(np.sum(mask == 1)),
            "Pixels nền": str(np.sum(mask == 0))
        }
    })

    # BƯỚC 3: Tìm contour
    contour = get_contour(mask)
    if contour is None:
        return {"error": "Không tìm thấy contour", "steps": steps}

    vis_contour = image.copy()
    cv2.drawContours(vis_contour, [contour], -1, (0, 255, 0), 3)

    steps.append({
        "step": 3,
        "title": "Tìm Contour",
        "description": "Từ mask, tìm đường viền (contour) bao quanh cá. Chọn contour lớn nhất để loại bỏ noise nhỏ.",
        "image": img_to_base64(vis_contour),
        "details": {
            "Số điểm contour": str(len(contour)),
            "Diện tích": f"{cv2.contourArea(contour):.0f} pixels²",
            "Chu vi": f"{cv2.arcLength(contour, True):.0f} pixels"
        }
    })

    # BƯỚC 4: Tìm trục chính bằng PCA
    center, main_axis, perp_axis = find_main_axis_pca(contour)

    vis_pca = image.copy()
    cv2.drawContours(vis_pca, [contour], -1, (0, 255, 0), 2)

    # Vẽ trục chính (vàng)
    length = 150
    pt1 = (center - length * main_axis).astype(int)
    pt2 = (center + length * main_axis).astype(int)
    cv2.line(vis_pca, tuple(pt1), tuple(pt2), (0, 255, 255), 3)

    # Vẽ trục phụ (cyan)
    pt3 = (center - 50 * perp_axis).astype(int)
    pt4 = (center + 50 * perp_axis).astype(int)
    cv2.line(vis_pca, tuple(pt3), tuple(pt4), (255, 255, 0), 2)

    # Vẽ tâm
    cv2.circle(vis_pca, tuple(center.astype(int)), 8, (0, 0, 255), -1)

    angle = np.arctan2(main_axis[1], main_axis[0]) * 180 / np.pi

    steps.append({
        "step": 4,
        "title": "Phân tích trục chính (PCA)",
        "description": "Principal Component Analysis tìm hướng có variance lớn nhất - đó là trục dọc thân cá. Robust hơn phương pháp '2 điểm xa nhất' vì sử dụng tất cả điểm contour.",
        "image": img_to_base64(vis_pca),
        "details": {
            "Tâm": f"({center[0]:.1f}, {center[1]:.1f})",
            "Góc trục chính": f"{angle:.1f}°",
            "Vector chính": f"({main_axis[0]:.3f}, {main_axis[1]:.3f})"
        }
    })

    # BƯỚC 5: Crop theo bounding box
    x, y, w, h = cv2.boundingRect(contour)
    pad = 10
    x, y = max(0, x - pad), max(0, y - pad)
    w = min(image.shape[1] - x, w + 2 * pad)
    h = min(image.shape[0] - y, h + 2 * pad)

    # Visualize bounding box trên ảnh gốc
    vis_bbox = image.copy()
    cv2.rectangle(vis_bbox, (x, y), (x + w, y + h), (255, 0, 0), 3)

    cropped = image[y:y+h, x:x+w]
    cropped_mask = mask[y:y+h, x:x+w]

    steps.append({
        "step": 5,
        "title": "Crop theo Bounding Box",
        "description": "Cắt ảnh theo hình chữ nhật bao quanh contour, thêm padding 10px để không mất chi tiết ở viền.",
        "image": img_to_base64(cropped),
        "bbox_vis": img_to_base64(vis_bbox),
        "details": {
            "Vị trí": f"({x}, {y})",
            "Kích thước crop": f"{w} x {h}",
            "Padding": "10 pixels"
        }
    })

    # BƯỚC 6: Xoay cá nằm ngang
    cropped_contour = get_contour(cropped_mask)
    if cropped_contour is not None:
        c_center, c_axis, _ = find_main_axis_pca(cropped_contour)
        rot_angle = np.arctan2(c_axis[1], c_axis[0]) * 180 / np.pi

        ch, cw = cropped.shape[:2]
        rot_center = (cw // 2, ch // 2)
        M = cv2.getRotationMatrix2D(rot_center, rot_angle, 1.0)

        cos, sin = abs(M[0, 0]), abs(M[0, 1])
        nw = int(ch * sin + cw * cos)
        nh = int(ch * cos + cw * sin)
        M[0, 2] += (nw - cw) / 2
        M[1, 2] += (nh - ch) / 2

        rotated = cv2.warpAffine(cropped, M, (nw, nh), borderValue=(255, 255, 255))
        rotated_mask = cv2.warpAffine(cropped_mask, M, (nw, nh), borderValue=0)
    else:
        rotated = cropped
        rotated_mask = cropped_mask
        rot_angle = 0

    steps.append({
        "step": 6,
        "title": "Xoay cá nằm ngang",
        "description": "Xoay ảnh theo góc trục chính để cá luôn nằm ngang. Điều này giúp chuẩn hóa hướng của cá, giúp so sánh feature chính xác hơn.",
        "image": img_to_base64(rotated),
        "details": {
            "Góc xoay": f"{rot_angle:.1f}°",
            "Kích thước sau xoay": f"{rotated.shape[1]} x {rotated.shape[0]}",
            "Border fill": "Trắng (255, 255, 255)"
        }
    })

    # BƯỚC 7: Resize về kích thước cố định
    final = cv2.resize(rotated, (256, 128))
    final_mask = cv2.resize(rotated_mask, (256, 128), interpolation=cv2.INTER_NEAREST)

    # Visualize 3 vùng head/body/tail
    vis_parts = final.copy()
    h_final, w_final = final.shape[:2]

    # Chia 3 phần theo chiều ngang (25% - 50% - 25%)
    cv2.line(vis_parts, (w_final//4, 0), (w_final//4, h_final), (255, 0, 0), 2)
    cv2.line(vis_parts, (3*w_final//4, 0), (3*w_final//4, h_final), (255, 0, 0), 2)

    cv2.putText(vis_parts, "Head", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
    cv2.putText(vis_parts, "Body", (w_final//4 + 10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
    cv2.putText(vis_parts, "Tail", (3*w_final//4 + 10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)

    steps.append({
        "step": 7,
        "title": "Resize & Phân vùng",
        "description": "Resize về kích thước cố định 256x128 pixels. Ảnh được chia thành 3 vùng: Head (đầu), Body (thân), Tail (đuôi) để trích xuất feature riêng cho từng phần.",
        "image": img_to_base64(final),
        "parts_vis": img_to_base64(vis_parts),
        "mask": mask_to_base64(final_mask),
        "details": {
            "Kích thước cuối": "256 x 128 pixels",
            "Tỉ lệ": "2:1 (ngang:dọc)",
            "Phân vùng": "Head (0-64px), Body (64-192px), Tail (192-256px)"
        }
    })

    # ========== BƯỚC 8+: TRÍCH XUẤT FEATURE (tùy loại) ==========
    feature_steps = _extract_feature_steps(final, final_mask, feature_type, img_to_base64)
    for step in feature_steps:
        step["step"] = len(steps) + 1
        steps.append(step)

    return {
        "success": True,
        "total_steps": len(steps),
        "steps": steps
    }
