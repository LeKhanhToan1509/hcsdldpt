# Color Moments (Đặc trưng Moment Màu)

## Ý tưởng chính

Thay vì nhớ tất cả màu sắc trong ảnh, **Color Moments** chỉ nhớ **3 thông tin quan trọng** về phân phối màu:

1. **Màu trung bình** - Cá này tổng thể có máu gì chủ yếu?
2. **Độ đa dạng màu** - Màu có đồng nhất hay khác nhau?
3. **Độ lệch của màu** - Màu tập trung ở tối hay sáng?

**Ví dụ**: Thay vì ghi nhớ "đỏ 10px, đỏ 5px, cam 8px... ..." (nặng), chỉ ghi "trung bình đỏ, độ đa dạng 0.3, hơi sáng".

**Ưu điểm**: 
- Compact: Chỉ 27 số thay vì 144 số (histogram)
- Nhanh: Tính trong chớp mắt
- Đủ tốt: Vẫn bắt được đặc điểm màu sắc chính

## Lý thuyết cơ bản

### Moment là gì?

**Moment** là các con số thống kê mô tả phân phối. Tưởng tượng bạn có một túi kẹo nhiều màu:

- **Moment 1 (Mean)**: Nếu lấy 1 kẹo ngẫu nhiên, trung bình sẽ là màu gì?
- **Moment 2 (Std Dev)**: Các kẹo có màu tương tự nhau hay rất khác nhau?
- **Moment 3 (Skewness)**: Trung bình các kẹo tập trung ở tối hay sáng?

## 3 thông tin về màu

### 1. Mean (Trung bình) - Màu chủ đạo

- **Ý nghĩa**: Nếu nhìn cá từ xa, tổng thể là màu gì?
- **Giá trị**: 0-1 (0=tối, 1=sáng)
- **Ví dụ**: 
  - Red channel = 0.8 → Cá đỏ rõ ràng
  - Green channel = 0.2 → Cá ít có đủ xanh
  
**So sánh hai loài**:
- Cá Nemo: R=0.8, G=0.4, B=0.1 (cam)
- Cá Xanh: R=0.2, G=0.7, B=0.6 (xanh dương)

### 2. Standard Deviation (Độ phân tán) - Màu có đồng nhất không?

- **Ý nghĩa**: Màu trên cá có nhất quán hay rất khác nhau?
- **Giá trị**: 0-0.5
  - 0.05 = Cá một màu (ví dụ: toàn đỏ)
  - 0.3 = Cá có nhiều sắc thái (vảy đa sắc)
  
**Ví dụ**: 
- Cá Nemo (cam trơn): Độ phân tán = 0.1
- Cá vằn: Độ phân tán = 0.3 (cam + trắng)

### 3. Skewness (Độ lệch) - Màu thiên về tối hay sáng?

- **Ý nghĩa**: Tổng thể cá thiên về tối hay sáng?
- **Giá trị**: -1 đến 1
  - Dương = Thiên tối (nhiều vảy tối)
  - Âm = Thiên sáng (nhiều vảy sáng)
  - 0 = Cân bằng

**Ví dụ**:
- Cá đen + trắng: Skewness ≈ 0 (cân bằng)
- Cá đỏ tối: Skewness > 0 (thiên tối)

## Cách tính

### Bước 1: Chia 3 phần cá

```
Đầu (Head): 0-25%    → Mắt, mang
Thân (Body): 25-75%  → Thân chính
Đuôi (Tail): 75-100% → Vây đuôi
```

### Bước 2: Với mỗi phần, tính 3 moment cho từng kênh R, G, B

```
Ví dụ: Head
  - Đỏ (R): Mean=0.8, StdDev=0.1, Skewness=0.2
  - Xanh lá (G): Mean=0.3, StdDev=0.15, Skewness=-0.1
  - Xanh dương (B): Mean=0.2, StdDev=0.12, Skewness=0.05

→ 9 số cho Head
```

### Bước 3: Ghép lại

```
Color Moments Vector = [Head_R, Head_G, Head_B, 
                        Body_R, Body_G, Body_B,
                        Tail_R, Tail_G, Tail_B]

Tổng: 3 phần × 3 kênh × 3 moment = 27 chiều
```

## Khi nào dùng Color Moments?

✅ **Tốt cho:**
- Cá cùng loài có màu nhất quán
- Phân biệt cá theo màu chủ yếu (cá đỏ vs cá xanh)
- Cần tốc độ nhanh

❌ **Kém hiệu quả khi:**
- Cá cùng loài nhưng chụp ở các điều kiện sáng khác nhau
- Màu không phải đặc trưng (ví dụ: cá đen đều)

## Chi tiết kỹ thuật (tùy chọn)

Công thức tính (cho những ai muốn hiểu sâu):

```
Mean: μ = (1/N) × Σ pᵢ

Standard Deviation: σ = √[(1/N) × Σ (pᵢ - μ)²]

Skewness: s = (1/N) × Σ [(pᵢ - μ)/σ]³
```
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
