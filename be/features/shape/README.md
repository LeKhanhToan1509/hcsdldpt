# Shape Features (Đặc trưng hình dạng)

## Tổng quan

Trích xuất đặc trưng dựa trên **hình dạng** của cá thay vì màu sắc. Kết hợp 3 phương pháp:

1. **Hu Moments** (7 chiều) - Bất biến với xoay, scale, dịch chuyển
2. **Geometric Features** (8 chiều) - Các tỉ lệ hình học
3. **Fourier Descriptors** (16 chiều) - Mô tả contour bằng tần số

**Tổng: 31 chiều**

## 1. Hu Moments

### Hu Moments là gì?

Hu Moments là 7 giá trị được tính từ image moments, có tính chất **bất biến** với:
- **Translation**: Di chuyển vị trí không ảnh hưởng
- **Scale**: Phóng to/thu nhỏ không ảnh hưởng  
- **Rotation**: Xoay ảnh không ảnh hưởng

### Công thức

Từ central moments μ_pq, tính normalized moments η_pq, rồi tính 7 Hu moments:

```
h1 = η20 + η02
h2 = (η20 - η02)² + 4η11²
h3 = (η30 - 3η12)² + (3η21 - η03)²
... (và 4 công thức phức tạp hơn)
```

### Xử lý

- Áp dụng **log transform** vì giá trị có range rất lớn
- Normalize về [-1, 1]

## 2. Geometric Features

### 8 đặc trưng hình học

| Feature | Công thức | Ý nghĩa |
|---------|-----------|---------|
| **Aspect Ratio** | width / height | Tỉ lệ dài/rộng của bounding box |
| **Extent** | area / bbox_area | Cá chiếm bao nhiêu % bounding box |
| **Solidity** | area / convex_hull_area | Độ "đặc" của hình (lõm = thấp) |
| **Circularity** | 4π × area / perimeter² | Độ tròn (1 = tròn hoàn hảo) |
| **Convexity** | hull_perimeter / perimeter | Độ lồi của contour |
| **Compactness** | perimeter² / (4π × area) | Nghịch đảo circularity |
| **Rectangularity** | area / min_rect_area | Giống hình chữ nhật bao nhiêu |
| **Elongation** | minor_axis / major_axis | Độ thon dài (từ ellipse fit) |

### Ví dụ

- Cá dài thon: Aspect Ratio cao, Elongation thấp
- Cá tròn: Circularity cao, Aspect Ratio ≈ 1
- Cá có vây nhọn: Solidity thấp (nhiều phần lõm)

## 3. Fourier Descriptors

### Ý tưởng

Coi contour như một tín hiệu 1D phức (x + j×y), áp dụng FFT để chuyển sang miền tần số.

- **Tần số thấp**: Hình dạng tổng thể (oval, dài, tròn)
- **Tần số cao**: Chi tiết nhỏ (vây, răng cưa)

### Chuẩn hóa

1. **Bỏ DC component** (F[0]): Loại bỏ ảnh hưởng của vị trí
2. **Chia cho |F[1]|**: Loại bỏ ảnh hưởng của scale
3. **Lấy magnitude**: Loại bỏ ảnh hưởng của rotation

### Output

Lấy 16 hệ số Fourier (8 tần số dương + 8 tần số âm)

## So sánh với Histogram

| Tiêu chí | Histogram | Shape |
|----------|-----------|-------|
| Dựa trên | Màu sắc | Hình dạng |
| Số chiều | 144 | 31 |
| Phân biệt | Cá cùng màu khác loài: KÉM | Cá cùng màu khác loài: TỐT |
| Robust | Thay đổi ánh sáng: TỐT (CDF) | Chất lượng contour: QUAN TRỌNG |
| Tốc độ | Nhanh | Nhanh |

## Khi nào dùng Shape?

- Cá có hình dạng đặc trưng (dài, tròn, vây lớn)
- Muốn phân biệt cá cùng màu
- Kết hợp với Histogram để tăng độ chính xác

## Thông số kỹ thuật

| Thông số | Giá trị |
|----------|---------|
| **Số chiều** | 31 |
| **Hu Moments** | 7 (index 0-6) |
| **Geometric** | 8 (index 7-14) |
| **Fourier** | 16 (index 15-30) |
| **Phạm vi giá trị** | [-1, 1] hoặc [0, 1] |

## Hạn chế

- Phụ thuộc nhiều vào chất lượng tách nền
- Cá cùng loài khác pose có thể khác shape
- Không bắt được texture, pattern trên thân cá
