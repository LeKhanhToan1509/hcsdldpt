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


@router.post("/demo")
async def preprocess_demo(file: UploadFile = File(...)):
    """
    Demo từng bước tiền xử lý ảnh cá

    Returns các bước:
    1. Ảnh gốc
    2. Tách nền (GrabCut)
    3. Tìm contour
    4. Trục chính (PCA)
    5. Crop
    6. Xoay
    7. Resize cuối cùng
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

    # Chia 3 phần theo chiều ngang
    cv2.line(vis_parts, (w_final//3, 0), (w_final//3, h_final), (255, 0, 0), 2)
    cv2.line(vis_parts, (2*w_final//3, 0), (2*w_final//3, h_final), (255, 0, 0), 2)

    cv2.putText(vis_parts, "Head", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
    cv2.putText(vis_parts, "Body", (w_final//3 + 10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
    cv2.putText(vis_parts, "Tail", (2*w_final//3 + 10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)

    steps.append({
        "step": 7,
        "title": "Resize & Phân vùng",
        "description": "Resize về kích thước cố định 256x128 pixels. Ảnh được chia thành 3 vùng: Head (đầu), Body (thân), Tail (đuôi) để trích xuất histogram riêng cho từng phần.",
        "image": img_to_base64(final),
        "parts_vis": img_to_base64(vis_parts),
        "mask": mask_to_base64(final_mask),
        "details": {
            "Kích thước cuối": "256 x 128 pixels",
            "Tỉ lệ": "2:1 (ngang:dọc)",
            "Phân vùng": "Head (0-64px), Body (64-192px), Tail (192-256px)"
        }
    })

    # ========== BƯỚC 8-10: TRÍCH XUẤT HISTOGRAM ==========
    bins = 16
    h_f, w_f = final.shape[:2]

    parts_config = {
        'Head': (0, w_f // 4),
        'Body': (w_f // 4, 3 * w_f // 4),
        'Tail': (3 * w_f // 4, w_f)
    }

    histogram_data = {}
    all_raw_hists = []
    all_cdf_hists = []

    for part_name, (x_start, x_end) in parts_config.items():
        part_mask = np.zeros((h_f, w_f), dtype=np.uint8)
        part_mask[:, x_start:x_end] = 1
        part_mask = part_mask & final_mask

        pixel_count = int(part_mask.sum())

        if pixel_count > 0:
            hist_r = cv2.calcHist([final], [2], part_mask, [bins], [0, 256]).flatten()
            hist_g = cv2.calcHist([final], [1], part_mask, [bins], [0, 256]).flatten()
            hist_b = cv2.calcHist([final], [0], part_mask, [bins], [0, 256]).flatten()

            hist_r_norm = hist_r / pixel_count
            hist_g_norm = hist_g / pixel_count
            hist_b_norm = hist_b / pixel_count

            cdf_r = np.cumsum(hist_r_norm)
            cdf_g = np.cumsum(hist_g_norm)
            cdf_b = np.cumsum(hist_b_norm)

            histogram_data[part_name] = {
                'pixel_count': pixel_count,
                'raw': {'R': hist_r_norm.tolist(), 'G': hist_g_norm.tolist(), 'B': hist_b_norm.tolist()},
                'cdf': {'R': cdf_r.tolist(), 'G': cdf_g.tolist(), 'B': cdf_b.tolist()}
            }

            all_raw_hists.extend([hist_r_norm, hist_g_norm, hist_b_norm])
            all_cdf_hists.extend([cdf_r, cdf_g, cdf_b])
        else:
            histogram_data[part_name] = {
                'pixel_count': 0,
                'raw': {'R': [0]*bins, 'G': [0]*bins, 'B': [0]*bins},
                'cdf': {'R': [0]*bins, 'G': [0]*bins, 'B': [0]*bins}
            }
            all_raw_hists.extend([np.zeros(bins)]*3)
            all_cdf_hists.extend([np.zeros(bins)]*3)

    # Visualize histogram cho từng phần
    def draw_histogram_image(hist_data, title):
        img = np.ones((150, 200, 3), dtype=np.uint8) * 255
        colors = {'R': (0, 0, 255), 'G': (0, 200, 0), 'B': (255, 0, 0)}

        max_val = max(max(hist_data['R']), max(hist_data['G']), max(hist_data['B']), 0.001)

        for i, (channel, color) in enumerate(colors.items()):
            for j, val in enumerate(hist_data[channel]):
                x = 10 + j * 11
                h = int((val / max_val) * 100)
                cv2.rectangle(img, (x + i*3, 140 - h), (x + i*3 + 2, 140), color, -1)

        cv2.putText(img, title, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        return img

    # Ghép 3 histogram thành 1 ảnh
    hist_imgs = []
    for part_name in ['Head', 'Body', 'Tail']:
        hist_img = draw_histogram_image(histogram_data[part_name]['raw'], part_name)
        hist_imgs.append(hist_img)

    combined_hist = np.hstack(hist_imgs)

    steps.append({
        "step": 8,
        "title": "Tính Histogram RGB",
        "description": "Với mỗi phần (Head, Body, Tail), đếm số pixel theo giá trị màu R, G, B. Chia thành 16 bins (khoảng), mỗi bin đại diện cho 16 mức màu (0-15, 16-31, ..., 240-255). Sau đó normalize bằng cách chia cho tổng số pixel.",
        "image": img_to_base64(combined_hist),
        "histogram_data": histogram_data,
        "details": {
            "Số bins": "16 bins/channel",
            "Channels": "R, G, B (3 channels)",
            "Head pixels": str(histogram_data['Head']['pixel_count']),
            "Body pixels": str(histogram_data['Body']['pixel_count']),
            "Tail pixels": str(histogram_data['Tail']['pixel_count'])
        }
    })

    # Vẽ CDF
    cdf_imgs = []
    for part_name in ['Head', 'Body', 'Tail']:
        cdf_img = draw_histogram_image(histogram_data[part_name]['cdf'], f"{part_name} CDF")
        cdf_imgs.append(cdf_img)

    combined_cdf = np.hstack(cdf_imgs)

    steps.append({
        "step": 9,
        "title": "Cumulative Histogram (CDF)",
        "description": "Chuyển histogram thường sang Cumulative Distribution Function (CDF) bằng cách cộng dồn. CDF[i] = sum(hist[0:i]). Giúp robust với thay đổi ánh sáng, filter. Giá trị cuối luôn = 1.0.",
        "image": img_to_base64(combined_cdf),
        "details": {
            "Công thức": "CDF[i] = sum(hist[0] + hist[1] + ... + hist[i])",
            "Ưu điểm": "Ổn định với thay đổi exposure, filter màu",
            "Giá trị cuối": "Luôn = 1.0 (100%)"
        }
    })

    # Vector cuối cùng
    final_vector = np.concatenate(all_cdf_hists)

    # Visualize vector
    vec_img = np.ones((100, 400, 3), dtype=np.uint8) * 255
    vec_normalized = final_vector / (final_vector.max() + 1e-8)

    for i, val in enumerate(final_vector):
        x = int(i * 400 / len(final_vector))
        h = int(val * 80)
        color = (66, 133, 244) if i < 48 else (52, 168, 83) if i < 96 else (251, 188, 5)
        cv2.line(vec_img, (x, 90), (x, 90 - h), color, 2)

    cv2.putText(vec_img, "Head (0-47)", (10, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (66, 133, 244), 1)
    cv2.putText(vec_img, "Body (48-95)", (150, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (52, 168, 83), 1)
    cv2.putText(vec_img, "Tail (96-143)", (290, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (251, 188, 5), 1)

    steps.append({
        "step": 10,
        "title": "Feature Vector",
        "description": "Ghép CDF của 3 phần thành vector 144 chiều: Head(48) + Body(48) + Tail(48). Mỗi phần có 3 channels × 16 bins = 48 giá trị. Vector này đại diện cho đặc trưng màu sắc của con cá.",
        "image": img_to_base64(vec_img),
        "feature_vector": final_vector.tolist(),
        "details": {
            "Số chiều": "144 (3 parts × 3 channels × 16 bins)",
            "Head": "index 0-47 (R:0-15, G:16-31, B:32-47)",
            "Body": "index 48-95",
            "Tail": "index 96-143",
            "Phạm vi giá trị": "[0, 1]"
        }
    })

    return {
        "success": True,
        "total_steps": len(steps),
        "steps": steps
    }
