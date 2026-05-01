# HOG (Histogram of Oriented Gradients)

## Tổng quan

HOG là phương pháp trích xuất đặc trưng dựa trên **gradient** (đạo hàm ảnh). HOG capture được các **cạnh**, **đường viền**, và **pattern hướng** như sọc, vây của cá.

**Ưu điểm**: Bắt pattern tốt, robust với thay đổi màu sắc nhẹ, hiệu quả cho object detection.

## Lý thuyết Gradient

### Gradient là gì?

Gradient của ảnh là **đạo hàm** theo không gian, đo sự thay đổi intensity giữa các pixel liền kề.

```
Gradient = (∂I/∂x, ∂I/∂y) = (Gx, Gy)

Trong đó:
- I(x,y): Intensity tại pixel (x,y)
- Gx: Đạo hàm theo x (thay đổi ngang)
- Gy: Đạo hàm theo y (thay đổi dọc)
```

### Tại sao Gradient quan trọng?

- **Gradient lớn** = có cạnh (edge) tại đó
- **Gradient nhỏ** = vùng đồng nhất
- **Hướng gradient** = hướng vuông góc với cạnh

### Minh họa

```
Ảnh gốc:          Gradient Gx:        Gradient Gy:
┌─────────┐       ┌─────────┐         ┌─────────┐
│░░░░█████│       │0 0 0++++│         │0 0 0 0 0│
│░░░░█████│  →    │0 0 0++++│    +    │0 0 0 0 0│
│░░░░█████│       │0 0 0++++│         │0 0 0 0 0│
└─────────┘       └─────────┘         └─────────┘
  Cạnh dọc         Phát hiện            Không có
                   cạnh dọc             cạnh ngang
```

## Tính Gradient bằng Sobel

### Sobel Operator

Sobel là filter 3×3 để tính đạo hàm:

```
Sobel X (Gx):           Sobel Y (Gy):
┌────┬────┬────┐        ┌────┬────┬────┐
│ -1 │  0 │ +1 │        │ -1 │ -2 │ -1 │
├────┼────┼────┤        ├────┼────┼────┤
│ -2 │  0 │ +2 │        │  0 │  0 │  0 │
├────┼────┼────┤        ├────┼────┼────┤
│ -1 │  0 │ +1 │        │ +1 │ +2 │ +1 │
└────┴────┴────┘        └────┴────┴────┘
```

### Công thức tính:

```python
Gx = Sobel_X * Image  # Convolution
Gy = Sobel_Y * Image
```

## Magnitude và Orientation

### Magnitude (Độ lớn)

Đo **cường độ** của gradient (có cạnh mạnh hay yếu):

```
Magnitude = √(Gx² + Gy²)
```

- Magnitude lớn → Cạnh rõ ràng
- Magnitude nhỏ → Vùng mịn

### Orientation (Hướng)

Đo **hướng** của gradient (cạnh chạy theo hướng nào):

```
θ = arctan(Gy / Gx)
```

- θ = 0° → Cạnh dọc
- θ = 90° → Cạnh ngang
- θ = 45° → Cạnh chéo

### Minh họa Orientation

```
θ = 0°:    θ = 45°:    θ = 90°:    θ = 135°:
  │          ╲           ───          ╱
  │           ╲                      ╱
  │            ╲                    ╱
Cạnh dọc    Cạnh chéo   Cạnh ngang  Cạnh chéo
```

## HOG Pipeline

### Bước 1: Chuyển Grayscale

```python
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
```

HOG làm việc trên intensity, không cần màu.

### Bước 2: Tính Gradient

```python
Gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
Gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
```

### Bước 3: Tính Magnitude và Orientation

```python
magnitude = np.sqrt(Gx**2 + Gy**2)
orientation = np.arctan2(Gy, Gx) * 180 / np.pi
orientation = np.abs(orientation)  # Unsigned [0, 180)
```

**Unsigned Orientation**: Dùng [0°, 180°) thay vì [0°, 360°) vì cạnh hướng 0° và 180° giống nhau về mặt hình học.

### Bước 4: Chia Cells

Chia ảnh thành các ô nhỏ (cells), mỗi cell tính histogram riêng:

```
┌─────────┬─────────┐
│  Cell   │  Cell   │
│  (0,0)  │  (0,1)  │
├─────────┼─────────┤
│  Cell   │  Cell   │
│  (1,0)  │  (1,1)  │
└─────────┴─────────┘
```

### Bước 5: Tính Histogram cho mỗi Cell

Với mỗi cell:
1. Chia orientation thành n bins (thường 9 bins, mỗi bin 20°)
2. Vote vào bin tương ứng, **weighted by magnitude**

```
Bins (9 bins × 20°):
[0-20°] [20-40°] [40-60°] [60-80°] [80-100°] [100-120°] [120-140°] [140-160°] [160-180°]

Ví dụ: pixel có orientation=45°, magnitude=10
→ Vote 10 vào bin [40-60°]
```

### Bước 6: Block Normalization

Gộp nhiều cells thành block, normalize cùng nhau để robust với ánh sáng:

```python
block_hist = concatenate(cell_histograms)
block_hist = block_hist / (||block_hist|| + ε)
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
