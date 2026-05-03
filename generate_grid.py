import os
import cv2
import matplotlib.pyplot as plt

FISH_DIR = "fish"

def show_image_grid():
    if not os.path.exists(FISH_DIR):
        print(f"Không tìm thấy thư mục {FISH_DIR}")
        return

    # Lấy danh sách 15 file ảnh đầu tiên trong thư mục fish
    valid_exts = {'.png', '.jpg', '.jpeg', '.webp'}
    fish_files = [f for f in os.listdir(FISH_DIR) if os.path.splitext(f)[1].lower() in valid_exts]
    
    if not fish_files:
        print("Không có ảnh nào trong thư mục fish.")
        return

    # Lấy tối đa 15 file
    selected_files = fish_files[:15]
    
    # Tạo figure gồm 3 hàng, 5 cột để dán ảnh vào
    # Bấm chạy xong bạn có thể mở to cửa sổ để chụp màn hình
    fig, axes = plt.subplots(3, 5, figsize=(15, 8))
    fig.canvas.manager.set_window_title("Danh sách 15 mẫu ảnh cá")
    
    # Ẩn các lưới rỗng nếu có ít hơn 15 hình
    for ax in axes.flat:
        ax.axis('off')

    # Vẽ từng ảnh cá
    for i, file_name in enumerate(selected_files):
        img_path = os.path.join(FISH_DIR, file_name)
        
        # Đọc ảnh bằng OpenCV
        img = cv2.imread(img_path)
        if img is not None:
            # Resize ảnh về cùng một kích thước (ví dụ 256x128 theo chuẩn hệ thống)
            img = cv2.resize(img, (256, 128))
            
            # Chuyển BGR (mặc định của cv2) sang RGB cho matplotlib
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            # Chọn ô tương ứng trên lưới 3x5
            row = i // 5
            col = i % 5
            ax = axes[row, col]
            
            # Hiển thị ảnh
            ax.imshow(img)
            ax.set_title(f"Fish {i+1}", fontsize=10)
        else:
            print(f"Lỗi không thể đọc ảnh: {file_name}")

    plt.tight_layout()
    # Mở cửa sổ popup hiên thị ảnh
    plt.show()

if __name__ == "__main__":
    show_image_grid()