# Shape Features (Đặc trưng hình dạng)

## Ý tưởng chính

Thay vì nhìn **"Cá có màu gì?"**, Shape Features nhìn **"Cá có hình dáng như thế nào?"**

- Cá **dài, thon**: Lươn, cá kiếm
- Cá **tròn**: Cá nô
- Cá **có vây lớn**: Cá vàng, cá mao

Ngay cả khi cá cùng màu, hình dáng khác biệt sẽ giúp phân biệt.

## Kết hợp 3 phương pháp

Để mô tả hình dạng toàn diện:

1. **Hu Moments** (7 chiều) - Mô tả "cơ cấu" tổng thể
2. **Geometric Features** (8 chiều) - Các tỉ lệ hình học cụ thể
3. **Fourier Descriptors** (16 chiều) - Mô tả đường viền chi tiết

## 1. Hu Moments - Cơ cấu tổng thể

### Ý tưởng

**Hu Moments** là 7 con số đặc biệt:
- **Bất biến với xoay** (quay cá 90° vẫn giống nhau)
- **Bất biến với scale** (cá to hay bé vẫn giống nhau)
- **Bất biến với dịch chuyển** (cá ở trên hay dưới vẫn giống nhau)

**Tại sao quan trọng?** Vì ảnh cá được chụp từ nhiều góc, kích thước khác nhau. Hu Moments tự động normalize.

### Ví dụ

```
Cá Nemo chụp từ trên:  Hu_moments = [0.5, 0.2, 0.15, ...]
Cá Nemo chụp từ dưới (xoay 180°): Hu_moments = [0.5, 0.2, 0.15, ...]
                       ↑ Giống nhau!

Cá Nemo to:            Hu_moments = [0.5, 0.2, 0.15, ...]
Cá Nemo bé (scale):    Hu_moments = [0.5, 0.2, 0.15, ...]
                       ↑ Giống nhau!
```

## 2. Geometric Features - Tỉ lệ hình học

### 8 đặc trưng đơn giản

| Tên | Cách tính | Ý nghĩa | Ví dụ |
|-----|-----------|---------|--------|
| **Aspect Ratio** | chiều dài / chiều rộng | Cá dài hay tròn? | 2.5 = dài, 1.0 = tròn |
| **Extent** | diện tích cá / hình chữ nhật bao quanh | Cá chiếm box bao nhiêu %? | 0.8 = chiếm 80% |
| **Solidity** | diện tích cá / lồi bao | Cá "đặc" hay có lõm? | 0.95 = đặc, 0.7 = có vây |
| **Circularity** | tròn đến mức nào? | 1 = tròn tuyệt đối | 0.9 = tròn, 0.5 = dài |
| **Convexity** | chu vi lồi / chu vi thật | Contour lồi hay lõm? | 1.0 = lồi, 0.8 = có vã |
| **Rectangularity** | cá / hình chữ nhật nhỏ nhất | Giống HCN bao nhiêu? | 0.9 = HCN, 0.5 = tròn |
| **Elongation** | trục nhỏ / trục lớn | Độ thon dài | 0.2 = thon, 0.9 = tròn |
| **Perimeter/Area** | chu vi / diện tích | - | - |

### Ví dụ so sánh

```
Cá Nemo (cam, dài):     Aspect Ratio=2.0, Circularity=0.7
Cá Nô (tròn):           Aspect Ratio=1.1, Circularity=0.95
Cá thằn lằn (vây lớn):  Solidity=0.65, Convexity=0.75
```

## 3. Fourier Descriptors - Mô tả đường viền chi tiết

### Ý tưởng

**Fourier** có thể biến đổi bất kỳ hình dạng phức tạp thành các "tần số" đơn giản.

- **Tần số thấp**: Hình dạng tổng thể (dài, tròn, ...)
- **Tần số cao**: Chi tiết (vây, ngoặp, ...)

```
Cá thật:           FFT    Biểu diễn tần số
┌─────────┐        ─→    ███
│ ╱═══╲   │             ███
│╱─────╲  │             ██░░░
└───────┘             ░░░░░░░

Dễ so sánh: "Cá này có tần số cao không?" → Có vây hay không?
```

### Chuẩn hóa

Để bất biến với xoay/scale:
- **Bỏ DC component** (vị trí tuyệt đối)
- **Chia cho |F[1]|** (scale)
- **Lấy magnitude** (rotation)

→ Chỉ giữ **16 hệ số Fourier** quan trọng nhất

## So sánh các phương pháp Feature

| Tiêu chí | Histogram | Texture | Shape |
|----------|-----------|---------|-------|
| Nhìn vào | Màu sắc | Pattern, vảy | Hình dạng |
| Tốt cho | Cá cùng loài, cùng màu | Cá có sọc/vân | Cá khác hình dạng |
| Yếu khi | Chụp khác điều kiện sáng | Texture bị che | Contour thấp |
| Số chiều | 144 | 78 | 31 |

## Khi nào dùng Shape?

✅ **Tốt cho:**
- Cá khác loài, khác hình dạng rõ ràng
- Muốn phân biệt bằng **hình** thay vì **màu**
- Kết hợp với Histogram → Accuracy cao

❌ **Kém khi:**
- Ảnh contour xấu (bị blur, góc kém)
- Cá cùng hình dạng, khác màu (dùng Histogram)
| **Fourier** | 16 (index 15-30) |
| **Phạm vi giá trị** | [-1, 1] hoặc [0, 1] |

## Hạn chế

- Phụ thuộc nhiều vào chất lượng tách nền
- Cá cùng loài khác pose có thể khác shape
- Không bắt được texture, pattern trên thân cá
