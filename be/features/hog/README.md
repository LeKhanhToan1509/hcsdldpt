# HOG (Histogram of Oriented Gradients)

## Ý tưởng chính

**HOG** là phương pháp nhìn vào **các cạnh và hướng** của ảnh thay vì màu sắc hay hình dáng tổng thể.

Tưởng tượng bạn vẽ **các mũi tên nhỏ** trên ảnh, mũi tên chỉ theo hướng mà ảnh thay đổi nhanh nhất (cạnh). Sau đó đếm:
- Bao nhiêu mũi tên chỉ lên?
- Bao nhiêu chỉ xuống?
- Bao nhiêu chỉ ngang?

**Ưu điểm**: 
- Capture được **pattern, sọc, vây** tốt
- Robust với **thay đổi ánh sáng** nhẹ
- Dùng cho **object detection** hiệu quả

## Gradient là gì?

**Gradient** là measure **"sự thay đổi nhanh"** trong ảnh.

```
Pixel Tối: 0   0   0
           0  [?]  0      Nếu pixel [?] = 200
Pixel Sáng: 0  200  0     → Có cạnh tại đây (gradient lớn)

Pixel Tối:  0   0   0
           0  [?]  0      Nếu pixel [?] = 5
Pixel Tối:  0   5   0     → Không cạnh (gradient nhỏ)
```

## Hai hướng Gradient

Gradient không chỉ có độ lớn, mà còn **hướng**:

```
Gradient X (Gx):      Gradient Y (Gy):
Thay đổi từ trái→phải  Thay đổi từ trên→dưới

Ảnh có cạnh DỌC:    Gx = lớn, Gy = nhỏ
Ảnh có cạnh NGANG:  Gx = nhỏ, Gy = lớn
Ảnh có cạnh CHÉO:   Gx = trung bình, Gy = trung bình
```

### Ví dụ trực quan

```
Ảnh gốc:        Gradient mũi tên:
│░░░░█████│     │→→→↓↓↓↓↓↓→│
│░░░░█████│     │→→→↓↓↓↓↓↓→│  Cạnh DỌC: mũi tên trỏ xuống
│░░░░█████│     │→→→↓↓↓↓↓↓→│
└─────────┘     └──────────┘

Ảnh gốc:        Gradient mũi tên:
│░░░░░░░░░│     │─────────→│  Cạnh NGANG: mũi tên trỏ phải
│█████████│     │→→→→→→→→→→│
└─────────┘     └──────────┘
```

## Tính HOG

### Bước 1: Tính Gradient với Sobel

Sobel là bộ lọc đơn giản để tính đạo hàm:

```
Sobel X (Gx):        Sobel Y (Gy):
 -1  0 +1             -1 -2 -1
 -2  0 +2              0  0  0
 -1  0 +1             +1 +2 +1

Áp dụng lên ảnh → Tính Gx và Gy cho từng pixel
```

### Bước 2: Tính Magnitude (độ lớn) và Orientation (hướng)

```
Magnitude = √(Gx² + Gy²)  ← Cạnh mạnh hay yếu?
Orientation = arctan(Gy/Gx)  ← Cạnh chỉ hướng nào?
```

### Bước 3: Tính Histogram theo hướng

Chia ảnh thành **grid 8×8 pixels** (cell), trong mỗi cell:

1. **Lượng tử hóa hướng**: Chia 180° thành 9 bins (0°, 20°, 40°, ..., 160°)
2. **Vote theo magnitude**: Thêm magnitude vào bin tương ứng

```
Cell 8×8:
  Mũi tên ↑ (0°):    10 pixels
  Mũi tên ↗ (45°):   15 pixels
  Mũi tên → (90°):   20 pixels
  ...
  
Histogram: [10, 5, 15, 20, 8, 2, 1, 0, 3]  (9 bins)
```

### Bước 4: Bình thường hóa và Ghép

- **Ghép các cell** → Tạo block (thường 2×2 cell = 36 bins)
- **Bình thường hóa block** (L2-norm) → Tránh được ảnh hưởng sáng tối
- **Ghép tất cả block** → HOG vector cuối cùng

## Chia 3 phần cá

Tương tự Histogram, chia cá thành 3 phần:

```
Đầu (Head):    HOG_9bins
Thân (Body):   HOG_9bins
Đuôi (Tail):   HOG_9bins

→ 3 × 9 = 27 chiều
```

(Hệ thống có thể dùng grid chi tiết hơn → Số chiều tăng)

## Tại sao HOG mạnh?

| Tiêu chí | HOG | Histogram | Texture |
|----------|-----|-----------|---------|
| Capture | Cạnh, hướng | Màu sắc | Pattern, kết cấu |
| Robust | Thay đổi ánh sáng: TƯƠNG ĐỐI | TỐT (CDF) | TƯƠNG ĐỐI |
| Object Detection | RẤT TỐT | KHÔNG | Có thể |
| Cá thẳng | TỐT | TỐT | TỐT |

## Khi nào dùng HOG?

✅ **Tốt cho:**
- Cá có sọc, vân, cạnh rõ ràng
- Detect vây và các cấu trúc có hướng
- Kết hợp với Histogram → Accuracy cao

❌ **Kém khi:**
- Cá trơn, bề mặt đơn điệu
- Ảnh bị blur, mất chi tiết

## Chi tiết kỹ thuật (tùy chọn)

### Pipeline HOG

1. **Chuyển Grayscale**: Bỏ màu, chỉ giữ độ sáng
2. **Tính Gradient**: Dùng Sobel filter
3. **Lượng tử hóa Orientation**: Chia 180° thành 9 bins
4. **Cell Voting**: Mỗi pixel "bình chọn" cho bin tương ứng, theo độ lớn gradient
5. **Block Normalization**: Gộp cells, chuẩn hóa để bất biến ánh sáng
6. **Ghép Vector**: Nối tất cả blocks → HOG vector cuối

**Công thức tính:**
```
Magnitude = √(Gx² + Gy²)
Orientation = arctan(Gy / Gx)
```

## Cấu trúc Feature Vector

Trong hệ thống này:

```
- Chia ảnh thành 3 parts (Head, Body, Tail)
- Mỗi part chia thành 2×2 = 4 cells
- Mỗi cell có 9 bins
- Mỗi part: 4 × 9 = 36 giá trị
- Tổng: 3 × 36 = 108 chiều
```

```
feature = [
    # Head (36 giá trị)
    cell_00[9 bins], cell_01[9 bins],
    cell_10[9 bins], cell_11[9 bins],
    
    # Body (36 giá trị)
    cell_00[9 bins], cell_01[9 bins],
    cell_10[9 bins], cell_11[9 bins],
    
    # Tail (36 giá trị)
    cell_00[9 bins], cell_01[9 bins],
    cell_10[9 bins], cell_11[9 bins]
]
```

## Ý nghĩa của HOG Histogram

### Dominant Orientation

Bin có giá trị cao nhất cho biết **hướng cạnh chủ đạo**:

| Bin Peak | Ý nghĩa |
|----------|---------|
| 0-20° | Nhiều cạnh dọc (vây đuôi thẳng) |
| 80-100° | Nhiều cạnh ngang (sọc ngang) |
| 40-60°, 120-140° | Nhiều cạnh chéo |
| Phẳng đều | Không có hướng chủ đạo (texture random) |

### Ví dụ cá có sọc ngang

```
Orientation Histogram:
[0-20°]   ▓░░░░  (ít)
[20-40°]  ▓░░░░  (ít)
[40-60°]  ▓▓░░░  (trung bình)
[60-80°]  ▓▓▓▓░  (nhiều)
[80-100°] ▓▓▓▓▓  (rất nhiều)  ← Peak
[100-120°]▓▓▓▓░  (nhiều)
[120-140°]▓▓░░░  (trung bình)
[140-160°]▓░░░░  (ít)
[160-180°]▓░░░░  (ít)

→ Cá có nhiều sọc ngang (dominant orientation ~90°)
```

## So sánh với các Features khác

| Feature | Bắt được | Không bắt được |
|---------|----------|----------------|
| **Histogram** | Màu sắc | Hình dạng, pattern |
| **Shape** | Hình dạng tổng thể | Texture, sọc |
| **Texture (LBP)** | Texture cục bộ | Hướng pattern |
| **HOG** | Cạnh, sọc, hướng | Màu sắc |

## Khi nào dùng HOG?

### Nên dùng:
- Cá có sọc rõ ràng (sọc ngang, dọc, chéo)
- Cá có vây đặc trưng
- Cần phân biệt cá có texture tương tự nhưng pattern hướng khác

### Không nên dùng đơn lẻ:
- Cá trơn, không có pattern
- Cần phân biệt bằng màu sắc

## Thông số kỹ thuật

| Thông số | Giá trị |
|----------|---------|
| **Số chiều** | 108 |
| **Orientation bins** | 9 (mỗi bin 20°) |
| **Orientation range** | [0°, 180°) unsigned |
| **Cells per part** | 2×2 = 4 |
| **Parts** | 3 (Head, Body, Tail) |
| **Normalization** | L2 norm |

## Công thức toán học

### Gradient

```
G = ∇I = (∂I/∂x, ∂I/∂y)
```

### Magnitude

```
|G| = √((∂I/∂x)² + (∂I/∂y)²)
```

### Orientation

```
θ = arctan2(∂I/∂y, ∂I/∂x)
```

### Histogram Voting

```
bin(θ) = floor(θ / bin_width)
histogram[bin(θ)] += |G|
```

### L2 Normalization

```
h_normalized = h / √(||h||² + ε²)
```

## Ưu điểm của HOG

1. **Robust với ánh sáng**: Normalize theo block
2. **Bắt local structure**: Histogram per cell
3. **Rotation sensitive**: Phân biệt được hướng pattern
4. **Proven effective**: Nổi tiếng trong object detection (Dalal & Triggs 2005)

## Hạn chế

1. **Không bắt màu**: Chỉ dùng grayscale
2. **Sensitive với rotation lớn**: Cá xoay 90° sẽ có HOG khác
3. **Fixed cell size**: Có thể miss details ở scale khác
