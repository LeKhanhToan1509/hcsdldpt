# Histogram RGB 3 Phần

## Tổng quan

Trích xuất đặc trưng màu sắc bằng cách chia ảnh cá thành 3 phần và tính histogram RGB cho từng phần.

## Tiền xử lý (Preprocessing)

Trước khi trích xuất histogram, ảnh được tiền xử lý qua các bước:

1. **GrabCut**: Tách nền thô bằng thuật toán segmentation
2. **Morphology Close**: Lấp các lỗ hổng bên trong cá
3. **Morphology Open**: Loại bỏ noise nhỏ bên ngoài
4. **Gaussian Blur + Threshold**: Làm mượt viền contour
5. **PCA Rotation**: Xoay cá nằm ngang theo trục chính
6. **Resize**: Chuẩn hóa về 256×128 pixels

## Cách hoạt động

### Bước 1: Chia ảnh thành 3 phần

Sau khi tiền xử lý, ảnh cá có kích thước cố định 256x128 pixels và nằm ngang. Chia theo chiều ngang:

| Phần | Vị trí | Tỉ lệ | Đặc điểm |
|------|--------|-------|----------|
| **Head (Đầu)** | 0 - 85 px | 33% | Mắt, miệng, mang |
| **Body (Thân)** | 85 - 170 px | 33% | Thân chính, vảy, sọc |
| **Tail (Đuôi)** | 170 - 256 px | 33% | Vây đuôi |

### Bước 2: Tính histogram cho mỗi phần

Với mỗi phần (Head, Body, Tail):

1. **Lọc pixel thuộc cá**: Chỉ tính pixel có mask > 0 (bỏ nền)
2. **Tính histogram**: Đếm số pixel theo giá trị màu, chia thành 16 bins cho mỗi kênh R, G, B
3. **Chuẩn hóa**: Chia cho tổng số pixel để được tỉ lệ phần trăm

### Bước 3: Ghép vector đặc trưng

```
feature_vector = [hist_head, hist_body, hist_tail]

Số chiều = 3 phần × 3 kênh (RGB) × 16 bins = 144 chiều
```

## Tại sao chia 3 phần?

Thay vì tính histogram cho toàn bộ ảnh, chia thành 3 phần giúp:

- **So sánh chính xác hơn**: Đầu so với đầu, thân so với thân, đuôi so với đuôi
- **Bắt được đặc trưng vùng**: Cá cùng loài thường có màu tương tự ở từng vùng
- **Phân biệt tốt hơn**: Hai loài cá có thể cùng tổng màu nhưng phân bố khác nhau

**Ví dụ**: Cá Nemo có thân màu cam với sọc trắng, đuôi màu cam. Cá khác có thể cùng tỉ lệ cam/trắng nhưng phân bố khác.

## Cumulative Histogram (CDF)

Hệ thống sử dụng **Cumulative Distribution Function (CDF)** thay vì histogram thường:

### Vấn đề với histogram thường:
- Khi ánh sáng thay đổi (filter, exposure), histogram bị dịch chuyển
- Cùng một con cá chụp ở điều kiện khác nhau sẽ có histogram khác nhau

### Giải pháp CDF:
- CDF tích lũy giá trị histogram từ bin 0 đến bin hiện tại
- Ổn định hơn với thay đổi ánh sáng
- Giá trị cuối luôn = 1.0, tự động chuẩn hóa

```
Histogram:     [0.1, 0.2, 0.3, 0.2, 0.1, 0.1]
CDF:           [0.1, 0.3, 0.6, 0.8, 0.9, 1.0]
```

## Thông số kỹ thuật

| Thông số | Giá trị | Mô tả |
|----------|---------|-------|
| **Số chiều** | 144 | 3 phần × 3 kênh × 16 bins |
| **Bins** | 16 | Số khoảng chia cho mỗi kênh màu |
| **Phạm vi giá trị** | [0, 1] | Đã chuẩn hóa |
| **Loại histogram** | Cumulative (CDF) | Robust với thay đổi ánh sáng |

## So sánh độ tương đồng

Sử dụng **Cosine Similarity** để so sánh hai vector đặc trưng:

```
similarity = (A · B) / (|A| × |B|)
```

- Giá trị từ 0 đến 1
- 1 = hoàn toàn giống nhau
- 0 = hoàn toàn khác nhau

## Ưu điểm và hạn chế

### Ưu điểm:
- Tính toán nhanh, đơn giản
- Không cần GPU hay model phức tạp
- Hoạt động tốt với ảnh chất lượng cao, nền sạch

### Hạn chế:
- Chỉ dựa vào màu sắc, không xét hình dạng
- Nhạy cảm với chất lượng tách nền
- Hai loài cá màu giống nhau khó phân biệt
