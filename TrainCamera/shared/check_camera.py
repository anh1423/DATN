import cv2

def list_cameras():
    print("\n" + "="*40)
    print("🔍 ĐANG QUÉT CÁC CAMERA KHẢ DỤNG...")
    print("="*40)
    
    available_cameras = []
    
    # Quét từ index 0 đến 10
    for index in range(10):
        cap = cv2.VideoCapture(index)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                backend = cap.getBackendName()
                
                print(f"✅ Camera Index {index}: OK")
                print(f"   - Resolution: {width}x{height}")
                print(f"   - FPS: {fps}")
                print(f"   - Backend: {backend}")
                available_cameras.append(index)
            else:
                print(f"⚠️  Camera Index {index}: Mở được nhưng không đọc được frame")
            cap.release()
        else:
            pass
            # print(f"❌ Camera Index {index}: Không mở được")
            
    print("\n" + "="*40)
    if available_cameras:
        print(f"🎉 Tìm thấy {len(available_cameras)} camera hoạt động tại index: {available_cameras}")
        print("👉 Hãy dùng một trong các số trên để nhập vào chương trình.")
    else:
        print("❌ Không tìm thấy camera nào!")
        print("   Kiểm tra lại kết nối USB hoặc quyền truy cập camera.")
    print("="*40 + "\n")

if __name__ == "__main__":
    list_cameras()
