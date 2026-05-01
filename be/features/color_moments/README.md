# Color Moments (Đặc trưng Moment Màu)

## Tổng quan

Color Moments là phương pháp mô tả **phân phối màu sắc** bằng các moment thống kê. Thay vì lưu toàn bộ histogram (144 giá trị), Color Moments chỉ lưu 3 thống kê đại diện cho mỗi kênh màu.

**Ưu điểm**: Compact (27 chiều vs 144 chiều histogram), vẫn capture được thông tin màu chính.

## Lý thuyết Moment

### Moment là gì?

Trong xác suất thống kê, **moment** là các đại lượng mô tả hình dạng của phân phối xác suất.

Cho biến ngẫu nhiên X với phân phối P(x):

```
Moment bậc n = E[Xⁿ] = ∫ xⁿ × P(x) dx
```

### Central Moments (Moment trung tâm)

Central moment đo độ phân tán quanh giá trị trung bình:

```
Central Moment bậc n = E[(X - μ)ⁿ]

Trong đó: μ = E[X] = Mean
```

## 3 Moments được sử dụng

### 1. Mean (Moment bậc 1) - Màu trung bình

```
μ = (1/N) × Σ pᵢ
```

- **Ý nghĩa**: Giá trị màu trung bình của vùng
- **Range**: [0, 1] (sau khi normalize từ [0, 255])
- **Ví dụ**: 
  - μ_R = 0.8 → Vùng có nhiều màu đỏ
  - μ_G = 0.2 → Vùng ít màu xanh lá

### 2. Standard Deviation (Moment bậc 2) - Độ phân tán

```
σ = √[(1/N) × Σ (pᵢ - μ)²]
```

- **Ý nghĩa**: Độ biến thiên của màu trong vùng
- **Range**: [0, ~0.5]
- **Ví dụ**:
  - σ = 0.05 → Màu đồng nhất (ít biến thiên)
  - σ = 0.3 → Màu đa dạng (nhiều biến thiên)

### 3. Skewness (Moment bậc 3) - Độ lệch

```
skewness = (1/N) × Σ [(pᵢ - μ)/σ]³
```

- **Ý nghĩa**: Đo độ bất đối xứng của phân phối màu
- **Range**: [-3, 3] (normalize về [-1, 1])
- **Ví dụ**:
  - skewness > 0 → Đuôi phải dài hơn (nhiều pixel tối, ít pixel sáng)
  - skewness < 0 → Đuôi trái dài hơn (nhiều pixel sáng, ít pixel tối)
  - skewness ≈ 0 → Phân phối đối xứng

### Minh họa Skewness

```
Skewness < 0 (Left-skewed):     Skewness = 0:        Skewness > 0 (Right-skewed):
    ▄▄▄▄                           ▄▄▄▄                         ▄▄▄▄
   ▄████▄                         ▄████▄                       ▄████▄
  ▄██████▄                       ▄██████▄                     ▄██████▄
 ▄████████▄▄▄▄                  ▄████████▄                ▄▄▄▄████████▄
 └──────────→                   └──────────→              └──────────→
 Đuôi bên trái                  Đối xứng                  Đuôi bên phải
```

## Cách tính trong hệ thống

### Bước 1: Chia 3 phần (Head, Body, Tail)

```
Head: 0% - 25%   (đầu cá)
Body: 25% - 75%  (thân cá)
Tail: 75% - 100% (đuôi cá)
```

### Bước 2: Với mỗi phần, tính moments cho R, G, B

```python
for part in [head, body, tail]:
    for channel in [R, G, B]:
        pixels = get_pixels(part, channel)
        
        mean = np.mean(pixels)           # Moment 1
        std = np.std(pixels)             # Moment 2
        skewness = scipy.stats.skew(pixels)  # Moment 3
```

### Bước 3: Ghép thành vector

```
feature = [
    head_R_mean, head_R_std, head_R_skew,
    head_G_mean, head_G_std, head_G_skew,
    head_B_mean, head_B_std, head_B_skew,
    
    body_R_mean, body_R_std, body_R_skew,
    body_G_mean, body_G_std, body_G_skew,
    body_B_mean, body_B_std, body_B_skew,
    
    tail_R_mean, tail_R_std, tail_R_skew,
    tail_G_mean, tail_G_std, tail_G_skew,
    tail_B_mean, tail_B_std, tail_B_skew
]

Tổng = 3 parts × 3 channels × 3 moments = 27 chiều
```

## So sánh với Histogram

| Tiêu chí | Histogram | Color Moments |
|----------|-----------|---------------|
| **Số chiều** | 144 | 27 |
| **Thông tin** | Chi tiết (16 bins/channel) | Tóm tắt (3 stats/channel) |
| **Tốc độ tính** | Nhanh | Rất nhanh |
| **Robust noise** | Tốt (bins smooth) | Rất tốt (thống kê) |
| **Phân biệt màu** | Tốt | Trung bình |
| **Storage** | Lớn hơn | Nhỏ hơn 5x |

## Khi nào dùng Color Moments?

### Nên dùng:
- Cần feature vector nhỏ gọn
- So sánh nhanh với database lớn
- Kết hợp với các features khác

### Không nên dùng đơn lẻ:
- Cần phân biệt chi tiết màu (dùng Histogram)
- Cá có nhiều màu tương tự nhưng phân bố khác

## Thông số kỹ thuật

| Thông số | Giá trị |
|----------|---------|
| **Số chiều** | 27 |
| **Mean range** | [0, 1] |
| **Std range** | [0, ~0.5] |
| **Skewness range** | [-1, 1] (normalized) |
| **Parts** | 3 (Head, Body, Tail) |
| **Channels** | 3 (R, G, B) |

## Công thức toán học chi tiết

### Moment gốc (Raw Moment)

```
μ'ₙ = E[Xⁿ] = (1/N) Σᵢ xᵢⁿ
```

### Central Moment

```
μₙ = E[(X - μ)ⁿ] = (1/N) Σᵢ (xᵢ - μ)ⁿ
```

### Standardized Moment

```
γₙ = μₙ / σⁿ
```

### Các moment cụ thể:

| Moment | Công thức | Tên | Ý nghĩa |
|--------|-----------|-----|---------|
| μ'₁ | E[X] | Mean | Vị trí trung tâm |
| μ₂ | E[(X-μ)²] | Variance | Độ phân tán |
| √μ₂ | √Var(X) | Std Dev | Độ lệch chuẩn |
| γ₃ | μ₃/σ³ | Skewness | Độ bất đối xứng |
| γ₄ | μ₄/σ⁴ - 3 | Kurtosis | Độ nhọn (không dùng) |

## Ví dụ thực tế

### Cá Nemo (cam + trắng):

```
Head:  R_mean=0.85, G_mean=0.45, B_mean=0.15  → Cam đậm
Body:  R_mean=0.75, G_mean=0.40, B_mean=0.20  → Cam + sọc trắng
       R_std=0.25 (biến thiên cao do sọc)
Tail:  R_mean=0.80, G_mean=0.42, B_mean=0.18  → Cam
```

### Cá xanh dương:

```
Head:  R_mean=0.15, G_mean=0.35, B_mean=0.85  → Xanh đậm
Body:  R_mean=0.20, G_mean=0.40, B_mean=0.80  → Xanh
Tail:  R_mean=0.18, G_mean=0.38, B_mean=0.82  → Xanh
```

→ Cosine similarity giữa 2 cá này sẽ thấp vì moments khác nhau rõ rệt.
