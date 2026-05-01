"""
Image Preprocessing Pipeline

Pipeline:
1. Tách nền (GrabCut) → lấy mask của cá
2. Tìm contour lớn nhất
3. Tìm trục chính bằng PCA (robust hơn 2 điểm xa nhất)
4. Crop theo bounding box
5. Xoay cá nằm ngang theo trục PCA
6. Resize về 256x128
"""

import cv2
import numpy as np


def remove_background(image):
    """
    BƯỚC 1: Tách nền bằng GrabCut + Morphology

    GrabCut là thuật toán segmentation dựa trên graph cut.
    Morphology giúp làm sạch mask, lấp lỗ hổng, làm mượt viền.

    Pipeline:
    1. GrabCut để tách nền thô
    2. Morphology Close: lấp lỗ hổng bên trong
    3. Morphology Open: loại bỏ noise nhỏ
    4. Gaussian Blur + Threshold: làm mượt viền
    """
    h, w = image.shape[:2]

    # Resize nhỏ để xử lý nhanh hơn (GrabCut chậm với ảnh lớn)
    scale = min(1.0, 400 / max(h, w))
    small = cv2.resize(image, None, fx=scale, fy=scale)

    sh, sw = small.shape[:2]
    mask = np.zeros((sh, sw), np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)

    rect = (5, 5, sw - 10, sh - 10)

    # Chạy GrabCut 3 iterations (tăng từ 2)
    cv2.grabCut(small, mask, rect, bgd, fgd, 3, cv2.GC_INIT_WITH_RECT)

    mask2 = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')

    # Scale mask về kích thước gốc
    if scale < 1.0:
        mask2 = cv2.resize(mask2, (w, h), interpolation=cv2.INTER_NEAREST)

    # ========== MORPHOLOGY OPERATIONS ==========
    # Kernel size tỉ lệ với kích thước ảnh
    k_size = max(3, min(h, w) // 50)
    if k_size % 2 == 0:
        k_size += 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_size, k_size))

    # Close: lấp lỗ hổng bên trong (dilate → erode)
    mask2 = cv2.morphologyEx(mask2, cv2.MORPH_CLOSE, kernel, iterations=2)

    # Open: loại bỏ noise nhỏ bên ngoài (erode → dilate)
    kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask2 = cv2.morphologyEx(mask2, cv2.MORPH_OPEN, kernel_small, iterations=1)

    # Làm mượt viền bằng Gaussian blur + threshold
    mask_blur = cv2.GaussianBlur(mask2.astype(np.float32), (5, 5), 0)
    mask2 = (mask_blur > 0.5).astype(np.uint8)

    return mask2


def get_contour(mask):
    """
    BƯỚC 2: Tìm contour lớn nhất

    Contour là đường viền của object trong mask.
    Lấy contour lớn nhất = viền cá (bỏ noise nhỏ)
    """
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    return max(contours, key=cv2.contourArea)


def find_main_axis_pca(contour):
    """
    BƯỚC 3: Tìm trục chính bằng PCA

    PCA (Principal Component Analysis):
    - Tìm hướng có variance lớn nhất = trục dọc cá
    - Robust hơn "2 điểm xa nhất" vì dùng TẤT CẢ điểm
    - Không bị ảnh hưởng bởi vây nhô ra

    Returns:
        center: tâm của contour
        main_axis: vector đơn vị của trục chính
        perp_axis: vector vuông góc (trục phụ)
    """
    points = contour.reshape(-1, 2).astype(np.float32)

    # Tâm = trung bình tọa độ
    center = np.mean(points, axis=0)

    # Tính covariance matrix
    centered = points - center
    cov = np.cov(centered.T)

    # Eigenvector của eigenvalue lớn nhất = hướng chính
    eigenvalues, eigenvectors = np.linalg.eig(cov)
    idx = np.argmax(eigenvalues)
    main_axis = eigenvectors[:, idx].real
    main_axis = main_axis / np.linalg.norm(main_axis)  # Normalize

    # Trục vuông góc (xoay 90 độ)
    perp_axis = np.array([-main_axis[1], main_axis[0]])

    return center, main_axis, perp_axis


def preprocess(image):
    """
    Pipeline tiền xử lý đầy đủ

    Input: Ảnh cá gốc (bất kỳ kích thước, hướng)
    Output: Ảnh 256x128, cá nằm ngang, đã tách nền

    Returns:
        final: Ảnh đã xử lý (256x128)
        final_mask: Mask tương ứng
        results: Dict chứa kết quả trung gian (để visualize)
    """
    results = {}
    results['original'] = image.copy()

    # ========== BƯỚC 1: Tách nền ==========
    mask = remove_background(image)
    results['mask'] = mask

    # ========== BƯỚC 2: Tìm contour ==========
    contour = get_contour(mask)
    if contour is None:
        return image, mask, results

    contour_img = image.copy()
    cv2.drawContours(contour_img, [contour], -1, (0, 255, 0), 2)
    results['contour'] = contour_img

    # ========== BƯỚC 3: Tìm trục chính (PCA) ==========
    center, main_axis, _ = find_main_axis_pca(contour)
    results['center'] = center
    results['main_axis'] = main_axis

    # Visualize trục PCA
    pca_img = image.copy()
    cv2.drawContours(pca_img, [contour], -1, (0, 255, 0), 2)
    pt1 = (center - 100 * main_axis).astype(int)
    pt2 = (center + 100 * main_axis).astype(int)
    cv2.line(pca_img, tuple(pt1), tuple(pt2), (0, 255, 255), 2)  # Đường vàng = trục chính
    cv2.circle(pca_img, tuple(center.astype(int)), 8, (255, 0, 0), -1)  # Chấm xanh = tâm
    results['pca'] = pca_img

    # ========== BƯỚC 4: Crop theo bounding box ==========
    x, y, w, h = cv2.boundingRect(contour)
    pad = 10  # Thêm padding
    x, y = max(0, x - pad), max(0, y - pad)
    w = min(image.shape[1] - x, w + 2 * pad)
    h = min(image.shape[0] - y, h + 2 * pad)

    cropped = image[y:y+h, x:x+w]
    cropped_mask = mask[y:y+h, x:x+w]
    results['cropped'] = cropped

    # ========== BƯỚC 5: Xoay cá nằm ngang ==========
    cropped_contour = get_contour(cropped_mask)
    if cropped_contour is not None:
        # Tính góc xoay từ trục PCA
        c_center, c_axis, _ = find_main_axis_pca(cropped_contour)
        angle = np.arctan2(c_axis[1], c_axis[0]) * 180 / np.pi
        results['angle'] = angle

        # Tạo rotation matrix
        ch, cw = cropped.shape[:2]
        rot_center = (cw // 2, ch // 2)
        M = cv2.getRotationMatrix2D(rot_center, angle, 1.0)

        # Tính kích thước mới (để không bị cắt góc)
        cos, sin = abs(M[0, 0]), abs(M[0, 1])
        nw = int(ch * sin + cw * cos)
        nh = int(ch * cos + cw * sin)
        M[0, 2] += (nw - cw) / 2
        M[1, 2] += (nh - ch) / 2

        # Xoay ảnh và mask
        rotated = cv2.warpAffine(cropped, M, (nw, nh), borderValue=(255, 255, 255))
        rotated_mask = cv2.warpAffine(cropped_mask, M, (nw, nh), borderValue=0)
    else:
        rotated = cropped
        rotated_mask = cropped_mask
        results['angle'] = 0

    results['rotated'] = rotated

    # ========== BƯỚC 6: Resize về 256x128 ==========
    # Kích thước cố định để feature vector luôn cùng dimension
    final = cv2.resize(rotated, (256, 128))
    final_mask = cv2.resize(rotated_mask, (256, 128), interpolation=cv2.INTER_NEAREST)
    results['final'] = final
    results['final_mask'] = final_mask

    return final, final_mask, results
