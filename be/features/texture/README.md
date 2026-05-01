# Texture Features (Đặc trưng kết cấu)

## Tổng quan

Trích xuất đặc trưng **kết cấu bề mặt** (texture) từ ảnh cá. Texture mô tả các pattern lặp lại như vảy, sọc, chấm trên thân cá.

Kết hợp 2 phương pháp:
1. **LBP (Local Binary Pattern)** - mô tả texture cục bộ
2. **GLCM (Gray Level Co-occurrence Matrix)** - thống kê texture

**Tổng: 78 chiều** (3 parts × 26)

## 1. LBP (Local Binary Pattern)

### LBP là gì?

LBP là phương pháp mô tả texture bằng cách so sánh mỗi pixel với các pixel lân cận.

### Cách hoạt động

**Bước 1**: Với mỗi pixel, so sánh với 8 neighbors:

```
┌───┬───┬───┐
│ 1 │ 2 │ 4 │
├───┼───┼───┤
│128│ C │ 8 │    C = Center pixel
├───┼───┼───┤
│ 64│ 32│ 16│
└───┴───┴───┘
```

**Bước 2**: Tạo mã 8-bit:
- Nếu neighbor >= center → bit = 1
- Nếu neighbor < center → bit = 0

**Ví dụ**:
```
┌────┬────┬────┐
│ 90 │ 80 │ 70 │
├────┼────┼────┤
│100 │ 85 │ 60 │    Center = 85
├────┼────┼────┤
│110 │ 95 │ 75 │
└────┴────┴────┘

So sánh: 90>=85? → 1, 80>=85? → 0, 70>=85? → 0...
Mã: 10001101 = 141
```

**Bước 3**: Tính histogram của các mã LBP

### Uniform LBP

- Chỉ giữ các pattern có **<= 2 transitions** (0→1 hoặc 1→0)
- Giảm từ 256 bins xuống ~59 bins
- Loại bỏ noise, giữ lại pattern có ý nghĩa

**Ví dụ uniform patterns**:
```
00000000 (0 transitions) - vùng đồng nhất
11111111 (0 transitions) - vùng đồng nhất  
00001111 (2 transitions) - cạnh
00111100 (2 transitions) - góc
```

**Non-uniform** (loại bỏ):
```
01010101 (8 transitions) - noise
10101010 (8 transitions) - noise
```

## 2. GLCM (Gray Level Co-occurrence Matrix)

### GLCM là gì?

Ma trận đồng hiện mức xám - đếm số cặp pixel có giá trị (i, j) ở khoảng cách d.

### Cách hoạt động

**Bước 1**: Quantize ảnh về 16 levels (giảm từ 256)

**Bước 2**: Với mỗi direction (0° và 90°), đếm cặp pixel:

```
Direction 0° (horizontal):
Pixel A → Pixel B (cạnh nhau ngang)

Direction 90° (vertical):
Pixel A
   ↓
Pixel B (cạnh nhau dọc)
```

**Bước 3**: Tạo ma trận 16×16, GLCM[i,j] = số cặp có giá trị (i,j)

**Bước 4**: Tính 4 thống kê:

| Thống kê | Ý nghĩa | Công thức |
|----------|---------|-----------|
| **Contrast** | Độ tương phản cục bộ | Σ(i-j)² × P(i,j) |
| **Correlation** | Tương quan pixel-neighbor | Σ(i-μᵢ)(j-μⱼ)P(i,j)/(σᵢσⱼ) |
| **Energy** | Tính đồng nhất (uniform) | Σ P(i,j)² |
| **Homogeneity** | Độ đồng đều | Σ P(i,j)/(1+\|i-j\|) |

### Ý nghĩa các thống kê

| Texture | Contrast | Energy | Homogeneity |
|---------|----------|--------|-------------|
| Smooth (mịn) | Thấp | Cao | Cao |
| Rough (thô) | Cao | Thấp | Thấp |
| Vảy nhỏ | Trung bình | Trung bình | Trung bình |
| Sọc rõ | Cao | Thấp | Thấp |

## Cấu trúc Feature Vector

```
feature = [
    # Head (26 giá trị)
    head_LBP(18),           # LBP histogram
    head_GLCM_0°(4),        # Contrast, Correlation, Energy, Homogeneity
    head_GLCM_90°(4),

    # Body (26 giá trị)
    body_LBP(18),
    body_GLCM_0°(4),
    body_GLCM_90°(4),

    # Tail (26 giá trị)
    tail_LBP(18),
    tail_GLCM_0°(4),
    tail_GLCM_90°(4)
]

Tổng = 3 × 26 = 78 chiều
```

## So sánh với các Features khác

| Feature | Mô tả | Phân biệt |
|---------|-------|-----------|
| **Histogram (RGB/HSV)** | Màu sắc | Cá khác màu |
| **Shape** | Hình dạng | Cá khác form |
| **Texture** | Kết cấu bề mặt | Cá có vảy/sọc/pattern khác |

## Khi nào dùng Texture?

- Cá có texture đặc trưng (vảy lớn, sọc rõ, chấm bi)
- Cá cùng màu, cùng shape nhưng khác pattern
- Kết hợp với Histogram + Shape để tăng độ chính xác

## Thông số kỹ thuật

| Thông số | Giá trị |
|----------|---------|
| **Số chiều** | 78 |
| **LBP bins** | 18 (compressed từ 59 uniform) |
| **GLCM levels** | 16 |
| **GLCM directions** | 2 (0° và 90°) |
| **GLCM stats** | 4 (contrast, correlation, energy, homogeneity) |

## Hạn chế

- Chuyển sang grayscale nên mất thông tin màu
- Phụ thuộc độ phân giải ảnh
- LBP nhạy cảm với blur/noise
- Cần ảnh có texture rõ ràng để phân biệt tốt
