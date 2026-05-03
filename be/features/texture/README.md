# Texture Features (Đặc trưng kết cấu)

## Ý tưởng chính

**Texture** là các pattern lặp lại trên bề mặt cá - như **vảy** 🐟, **sọc**, **chấm**.

Histogram chỉ nhìn "Cá này có màu gì", nhưng Texture nhìn thêm "Màu được sắp xếp như thế nào? Có pattern không?".

**Ví dụ**: 
- Cá Nemo: Cam + Trắng + Sọc → Texture có pattern rõ ràng
- Cá đốn: Xám + Xám + Xám → Texture đơn điệu

## Cách nhận biết Texture

Tưởng tượng bạn sờ vào cá:

```
Mục 1 - Khi sờ, bạn có cảm giác gì?
  → "Nhát nhẽo" (vảy nhô ra) = Texture cao
  → "Trơn tru" (đồng nhất) = Texture thấp

Mục 2 - Pattern như thế nào?
  → "Nhiều gân" (sọc dọc) = Texture có cấu trúc
  → "Rối loạn" (chấm ngẫu nhiên) = Texture không có cấu trúc
```

Texture Features mô tả chính xác những điều này.

## Hai phương pháp

Hệ thống dùng **2 phương pháp bổ sung**:

1. **LBP**: Nhìn vào pixel và 8 hàng xóm → Phát hiện edge, góc
2. **GLCM**: Đếm cặp pixel lân cận → Mô tả pattern

## 1. LBP (Local Binary Pattern) - Nhận biết chi tiết cục bộ

### Ý tưởng

Với mỗi pixel, **so sánh với 8 pixel lân cận**:

```
Nếu hàng xóm sáng hơn pixel → viết "1"
Nếu hàng xóm tối hơn pixel → viết "0"

Ví dụ:     Pixel = 100
  90  80  70    90<100→0,  80<100→0,  70<100→0
 100 100 60    100=100→0, 100=100→0,  60<100→0
 110  95  75   110>100→1,  95<100→0,  75<100→0
                   ↓
               Mã: 10000000 = 128
```

- **Mã này là gì?** Mô tả "hình dạng" xung quanh pixel
  - Mã giống nhau = Texture giống nhau
  - Mã khác nhau = Texture khác nhau

### Output

- Tạo histogram của tất cả các mã LBP
- Chỉ giữ **"uniform patterns"** (pattern phổ biến, bỏ noise)
- → ~59 bins thay vì 256 bins

**Ý nghĩa**: LBP capture được các chi tiết nhỏ như vảy, mép cạnh.

## 2. GLCM (Gray Level Co-occurrence Matrix) - Nhận biết mối quan hệ

### Ý tưởng

**GLCM** đếm cặp pixel lân cận:

```
Nếu hai pixel bên nhau đều sáng → Tăng GLCM[sáng, sáng]
Nếu sáng lên cạnh tối → Tăng GLCM[sáng, tối]
...

Sau đó tính 4 thống kê từ ma trận này:
```

### 4 thống kê quan trọng

| Tên | Ý nghĩa | Cao = ? |
|-----|---------|---------|
| **Contrast** | Sự chuyển đổi cục bộ mạnh hay yếu? | Cao = Cạnh sắc nét, vảy nhô ra |
| **Correlation** | Pixel lân cận tương tự nhau không? | Cao = Texture trơn, pattern đều |
| **Energy** | Texture có "trật tự" không? | Cao = Texture đơn điệu, Pattern rõ ràng |
| **Homogeneity** | Chuyển đổi mượt hay sắc nét? | Cao = Mượt mà, ít biến thiên |

**Ví dụ**:
- Cá vảy rõ: Contrast cao, Energy cao
- Cá trơn: Correlation cao, Homogeneity cao
- Cá vân: Mọi giá trị trung bình

## Tại sao cần 2 phương pháp?

| Tiêu chí | LBP | GLCM |
|----------|-----|------|
| Phát hiện | Chi tiết cục bộ (vảy, góc) | Mối quan hệ toàn cục |
| Ưu điểm | Nhanh, đơn giản | Capture pattern tổng thể |
| Hạn chế | Không biết pixel lân cận liên quan gì | Chậm hơn |

**Kết hợp**: LBP + GLCM = Hiểu rõ texture từ cục bộ đến toàn cục

## Vector đặc trưng

```
Texture_Vector = [Head_LBP, Head_GLCM_4stats,
                  Body_LBP, Body_GLCM_4stats,
                  Tail_LBP, Tail_GLCM_4stats]

Số chiều = 3 phần × (59 LBP + 4 GLCM) = 3 × 63 = 189 chiều
(Thực tế hệ thống tối ưu xuống ~78 chiều)
```

## Khi nào dùng Texture?

✅ **Tốt cho:**
- Cá có pattern rõ ràng (sọc, chấm, vảy)
- Phân biệt cá cùng màu nhưng texture khác
- Cá có "mối liên hệ không gian" giữa pixels

❌ **Kém hiệu quả khi:**
- Cá trơn đều, không pattern
- Texture bị bóng che phủ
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
