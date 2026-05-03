# Histogram RGB 3 Phần

## Ý tưởng chính

**Histogram** là một cách đơn giản để mô tả "thành phần màu" của ảnh.

Tưởng tượng bạn có 100 kẹo, đếm xem có bao nhiêu kẹo đỏ, xanh, vàng, v.v. Histogram làm tương tự với ảnh: "Bao nhiêu pixel màu đỏ sáng? Bao nhiêu pixel màu đỏ tối?..."

**Ưu điểm**: Đơn giản, nhanh, hiệu quả tốt để tìm cá cùng màu.

## Tại sao chia 3 phần?

Thay vì tính histogram cho toàn bộ ảnh, chia thành 3 phần:

| Phần | Là gì | Tại sao |
|------|-------|--------|
| **Đầu** (Head) | Mắt, mang, miệng | Cá cùng loài thường có màu tương tự ở đầu |
| **Thân** (Body) | Thân chính, vảy, sọc | Phần lớn, có đặc trưng loài rõ nhất |
| **Đuôi** (Tail) | Vây đuôi | Có thể khác màu đầu/thân |

**Ví dụ**: Cá Nemo có **thân cam** với **sọc trắng**, nhưng **đuôi vàng cam**. Nếu tính chung histogram, sẽ mất đi sự khác biệt này.

## Cách hoạt động

### Bước 1: Chuẩn bị ảnh

Ảnh được xử lý sơ bộ:
- Loại bỏ nền (chỉ giữ cá)
- Chuẩn hóa kích thước: 256 × 128 pixel
- Cá nằm ngang (xoay theo trục chính)

### Bước 2: Chia thành 3 phần

```
Ảnh sau xử lý: 256 × 128 pixels
┌────────────────────────────────┐
│ Đầu (0-64)                     │ ← 25%
├────────────────────────────────┤
│          Thân (64-192)         │ ← 50%
├────────────────────────────────┤
│         Đuôi (192-256)         │ ← 25%
└────────────────────────────────┘
```

### Bước 3: Đếm màu trong mỗi phần

Chia giá trị màu thành 16 "ngăn" (bins):

```
Kênh Đỏ (Red):
 0-15:  |█ Đỏ tối
16-31:  |███ Đỏ
32-47:  |████
48-63:  |████ 
64-79:  |██
80-95:  |
96-111: |
112-127:|
128-143:|
...

→ Histogram = [tần suất 0-15, tần suất 16-31, ...]
```

Làm tương tự với kênh Xanh (G) và Xanh dương (B).

### Bước 4: Chuẩn hóa

Chia tất cả giá trị cho tổng số pixel → Được tỉ lệ phần trăm (0-1)

```
Ví dụ: Đầu có 64 pixel
  - Đỏ bin 1: 10 pixel → 10/64 = 0.156
  - Đỏ bin 2: 8 pixel → 8/64 = 0.125
  ...
```

## Vector đặc trưng cuối cùng

```
Histogram_Vector = [Head_R, Head_G, Head_B, 
                    Body_R, Body_G, Body_B,
                    Tail_R, Tail_G, Tail_B]

Số chiều = 3 phần × 3 kênh × 16 bins = 144 chiều
```

## CDF: Robust hơn Histogram

**Vấn đề**: Khi chụp cá dưới ánh sáng khác nhau, histogram thay đổi rất nhiều:

```
Cá Nemo dưới ánh sáng bình thường:
  Đỏ: [10, 8, 5, 2, 1, ...]

Cá Nemo chụp ở ngoài nắng:
  Đỏ: [2, 5, 10, 15, 8, ...] ← Toàn bộ dịch chuyển!
```

**Giải pháp**: Sử dụng **CDF (Cumulative Distribution Function)**

```
Histogram:     [0.1, 0.2, 0.3, 0.2, 0.1, 0.1]
                      ↓
CDF:           [0.1, 0.3, 0.6, 0.8, 0.9, 1.0]
```

- CDF ổn định hơn khi ánh sáng thay đổi
- Giá trị cuối luôn = 1.0 (tự động chuẩn hóa)

## Khi nào dùng Histogram?

✅ **Tốt cho:**
- Cá cùng loài có màu tương tự (cá Nemo vs cá Dory)
- Ảnh chất lượng cao, điều kiện chụp ổn định
- Cần tốc độ nhanh + chính xác cao

❌ **Kém hiệu quả khi:**
- Ảnh chụp dưới ánh sáng rất khác nhau
- Cá cùng màu nhưng hình dạng khác (cần dùng Shape)

## Chi tiết kỹ thuật

| Thông số | Giá trị | Mô tả |
|----------|---------|-------|
| **Số chiều** | 144 | 3 phần × 3 kênh × 16 bins |
| **Bins** | 16 | Số khoảng chia cho mỗi kênh màu |
| **Phạm vi giá trị** | [0, 1] | Đã chuẩn hóa |
| **Loại histogram** | Cumulative (CDF) | Robust với thay đổi ánh sáng |

## So sánh hai cá

Để tìm cá giống nhau, so sánh 2 vector histogram bằng **Cosine Similarity**:

```
Điểm tương đồng = (A · B) / (|A| × |B|)

Kết quả: 0 → 1
- 1 = hoàn toàn giống nhau
- 0.5 = tương tự trung bình
- 0 = hoàn toàn khác nhau
```

**Ví dụ**: So sánh 2 Cá Nemo
- Nemo 1 vs Nemo 2 từ cùng loài: Similarity ≈ 0.9 (rất giống)
- Nemo 1 vs Cá Dory: Similarity ≈ 0.4 (khác)

### Hạn chế:
- Chỉ dựa vào màu sắc, không xét hình dạng
- Nhạy cảm với chất lượng tách nền
- Hai loài cá màu giống nhau khó phân biệt
