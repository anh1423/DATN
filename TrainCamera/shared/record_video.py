import cv2
import os
from datetime import datetime

# 9 tư thế cần train (theo folder hiện có)
POSTURES = [
    "Upper_body_hunched",
    "Leaning_backward",
    "Leaning_left",
    "Leaning_right",
    "Sitting_at_front_edge",
    "Leaning_forward",
    "Left_leg_crossed",
    "Right_leg_crossed",
    "Sitting_upright"
]

class VideoRecorder:
    def __init__(self, base_folder="videos"):
        self.base_folder = base_folder
        self.ensure_folders_exist()
        
    def ensure_folders_exist(self):
        """Tạo các folder cho mỗi tư thế nếu chưa có"""
        if not os.path.exists(self.base_folder):
            os.makedirs(self.base_folder)
        
        for posture in POSTURES:
            posture_folder = os.path.join(self.base_folder, posture)
            if not os.path.exists(posture_folder):
                os.makedirs(posture_folder)
                print(f"✓ Đã tạo folder: {posture_folder}/")
    
    def get_next_filename(self, posture):
        """Tạo tên file tự động với timestamp"""
        posture_folder = os.path.join(self.base_folder, posture)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{posture}_{timestamp}.mp4"
        return os.path.join(posture_folder, filename)
    
    def record_video(self, posture, duration=15, camera_index=0):
        """
        Quay video cho một tư thế
        
        Args:
            posture: Tên tư thế (phải nằm trong POSTURES)
            duration: Thời gian quay (giây), mặc định 15s
            camera_index: Index của camera (0 cho camera mặc định)
        """
        if posture not in POSTURES:
            print(f"❌ Tư thế '{posture}' không hợp lệ!")
            print(f"   Các tư thế hợp lệ: {', '.join(POSTURES)}")
            return False
        
        # Mở camera
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            print(f"❌ Không thể mở camera {camera_index}")
            return False
        
        # Cấu hình camera
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        if fps == 0:
            fps = 30  # Fallback nếu không lấy được FPS
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        print(f"\n📹 Camera: {width}x{height} @ {fps}fps")
        
        # Tạo tên file
        output_path = self.get_next_filename(posture)
        
        # Cấu hình video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        if not out.isOpened():
            print(f"❌ Không thể tạo file video: {output_path}")
            cap.release()
            return False
        
        print(f"\n{'='*60}")
        print(f"🎬 BẮT ĐẦU QUAY VIDEO")
        print(f"{'='*60}")
        print(f"📂 Tư thế: {posture}")
        print(f"⏱️  Thời gian: {duration} giây")
        print(f"💾 Lưu vào: {output_path}")
        print(f"\n💡 Hướng dẫn:")
        print(f"   - Ngồi vào tư thế '{posture}'")
        print(f"   - Di chuyển nhẹ trong tư thế (không quá lớn)")
        print(f"   - Nhấn 'q' để dừng sớm")
        print(f"   - Nhấn 's' để bỏ qua và không lưu")
        print(f"\n⏳ Đếm ngược 3 giây...")
        
        # Đếm ngược 3 giây
        for i in range(3, 0, -1):
            ret, frame = cap.read()
            if ret:
                countdown_frame = frame.copy()
                cv2.putText(countdown_frame, str(i), (width//2 - 50, height//2),
                           cv2.FONT_HERSHEY_SIMPLEX, 5, (0, 0, 255), 10)
                cv2.putText(countdown_frame, f"Posture: {posture}", (10, 40),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.imshow('Recording', countdown_frame)
                cv2.waitKey(1000)
        
        print("🔴 ĐANG QUAY...")
        
        # Quay video
        frame_count = 0
        total_frames = duration * fps
        recording = True
        save_video = True
        
        while recording and frame_count < total_frames:
            ret, frame = cap.read()
            
            if not ret:
                print("❌ Lỗi đọc frame từ camera")
                break
            
            # Ghi frame
            out.write(frame)
            frame_count += 1
            
            # Tính thời gian còn lại
            elapsed_time = frame_count / fps
            remaining_time = duration - elapsed_time
            
            # Vẽ thông tin lên frame
            display_frame = frame.copy()
            
            # Background cho text
            cv2.rectangle(display_frame, (0, 0), (width, 120), (0, 0, 0), -1)
            
            # Thông tin
            cv2.putText(display_frame, f"Posture: {posture}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.putText(display_frame, f"Time: {elapsed_time:.1f}s / {duration}s", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            cv2.putText(display_frame, f"Remaining: {remaining_time:.1f}s", (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
            
            # Progress bar
            bar_width = int((frame_count / total_frames) * (width - 20))
            cv2.rectangle(display_frame, (10, height - 30), (width - 10, height - 10), (50, 50, 50), -1)
            cv2.rectangle(display_frame, (10, height - 30), (10 + bar_width, height - 10), (0, 255, 0), -1)
            
            cv2.imshow('Recording', display_frame)
            
            # Xử lý phím
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("\n⏹️  Dừng quay sớm")
                recording = False
            elif key == ord('s'):
                print("\n🚫 Bỏ qua - Không lưu video")
                recording = False
                save_video = False
        
        # Giải phóng resources
        cap.release()
        out.release()
        cv2.destroyAllWindows()
        
        # Xử lý kết quả
        if save_video and frame_count > 0:
            file_size = os.path.getsize(output_path) / (1024 * 1024)  # MB
            print(f"\n✅ ĐÃ LƯU VIDEO")
            print(f"   📁 File: {output_path}")
            print(f"   📊 Frames: {frame_count}")
            print(f"   ⏱️  Duration: {frame_count/fps:.1f}s")
            print(f"   💾 Size: {file_size:.2f} MB")
            return True
        else:
            # Xóa file nếu không lưu
            if os.path.exists(output_path):
                os.remove(output_path)
                print(f"   🗑️  Đã xóa file: {output_path}")
            return False

def interactive_mode(camera_index=1):
    """Chế độ tương tác để quay video cho nhiều tư thế"""
    recorder = VideoRecorder()
    
    print("\n" + "="*60)
    print("QUAY VIDEO THU THẬP DỮ LIỆU - INTERACTIVE MODE")
    print("="*60)
    print("\n📋 Danh sách tư thế:")
    for i, posture in enumerate(POSTURES, 1):
        print(f"   {i:2d}. {posture}")
    
    print("\n💡 Hướng dẫn:")
    print("   - Chọn số thứ tự tư thế để quay")
    print("   - Nhập 'q' để thoát")
    print("   - Mỗi video nên 10-20 giây")
    print("   - Di chuyển nhẹ trong tư thế để tạo variation")
    print("="*60)
    
    while True:
        print("\n" + "-"*60)
        choice = input("\n🎬 Chọn tư thế để quay (1-10) hoặc 'q' để thoát: ").strip()
        
        if choice.lower() == 'q':
            print("\n👋 Kết thúc chương trình!")
            break
        
        try:
            posture_index = int(choice) - 1
            if 0 <= posture_index < len(POSTURES):
                posture = POSTURES[posture_index]
                
                # Hỏi thời gian quay
                duration_input = input(f"⏱️  Thời gian quay (giây, mặc định 15): ").strip()
                duration = int(duration_input) if duration_input else 15
                
                # Quay video
                success = recorder.record_video(posture, duration, camera_index)
                
                if success:
                    # Hỏi có muốn quay thêm video cho tư thế này không
                    more = input(f"\n🔄 Quay thêm video cho '{posture}'? (y/n): ").strip().lower()
                    if more == 'y':
                        continue
            else:
                print(f"❌ Số không hợp lệ! Chọn từ 1-{len(POSTURES)}")
        except ValueError:
            print("❌ Vui lòng nhập số hợp lệ hoặc 'q'")
        except KeyboardInterrupt:
            print("\n\n⚠️  Đã hủy bởi người dùng")
            break

def batch_mode(camera_index=0):
    """Chế độ quay hàng loạt - quay tất cả tư thế"""
    recorder = VideoRecorder()
    
    print("\n" + "="*60)
    print("QUAY VIDEO THU THẬP DỮ LIỆU - BATCH MODE")
    print("="*60)
    print(f"\n📋 Sẽ quay {len(POSTURES)} tư thế")
    
    duration_input = input("\n⏱️  Thời gian mỗi video (giây, mặc định 15): ").strip()
    duration = int(duration_input) if duration_input else 15
    
    videos_per_posture_input = input("🎬 Số video cho mỗi tư thế (mặc định 1): ").strip()
    videos_per_posture = int(videos_per_posture_input) if videos_per_posture_input else 1
    
    print(f"\n📊 Tổng cộng: {len(POSTURES)} tư thế × {videos_per_posture} videos = {len(POSTURES) * videos_per_posture} videos")
    
    confirm = input("\n✅ Bắt đầu? (y/n): ").strip().lower()
    if confirm != 'y':
        print("❌ Đã hủy")
        return
    
    success_count = 0
    total_count = 0
    
    for posture in POSTURES:
        print(f"\n{'='*60}")
        print(f"📹 TƯ THẾ: {posture.upper()}")
        print(f"{'='*60}")
        
        for video_num in range(videos_per_posture):
            print(f"\n🎬 Video {video_num + 1}/{videos_per_posture}")
            
            if video_num > 0:
                input(f"\n⏸️  Nhấn Enter để quay video tiếp theo...")
            
            total_count += 1
            if recorder.record_video(posture, duration, camera_index):
                success_count += 1
    
    print(f"\n{'='*60}")
    print(f"🎉 HOÀN THÀNH!")
    print(f"{'='*60}")
    print(f"✅ Thành công: {success_count}/{total_count} videos")
    print(f"\n🔜 Bước tiếp theo:")
    print(f"   1. Chạy: python data_collection.txt (xử lý video)")
    print(f"   2. Chạy: python train_classifier.py (train model)")

def main():
    print("\n" + "="*60)
    print("CHƯƠNG TRÌNH QUAY VIDEO THU THẬP DỮ LIỆU")
    print("="*60)
    print("\n📹 Chọn chế độ:")
    print("   1. Interactive Mode - Quay từng tư thế theo ý muốn")
    print("   2. Batch Mode - Quay tất cả tư thế tự động")
    print("="*60)
    
    # Chọn camera
    cam_input = input("\n📸 Nhập Camera Index (0=Laptop, 1=USB, Enter=0): ").strip()
    camera_index = int(cam_input) if cam_input.isdigit() else 0
    print(f"   => Đã chọn Camera {camera_index}")
    
    mode = input("\nChọn chế độ (1/2): ").strip()
    
    if mode == '1':
        interactive_mode(camera_index)
    elif mode == '2':
        batch_mode(camera_index)
    else:
        print("❌ Lựa chọn không hợp lệ!")

if __name__ == "__main__":
    try:
        import cv2
        print("✅ OpenCV đã cài đặt")
    except ImportError:
        print("❌ Thiếu OpenCV!")
        print("Cài đặt: pip install opencv-python")
        exit(1)
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Đã thoát chương trình!")
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
