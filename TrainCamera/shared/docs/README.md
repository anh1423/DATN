# Hệ thống Phân loại Tư thế Ngồi (Posture Classification System)

Hệ thống sử dụng MediaPipe Pose và Random Forest để phân loại 9 tư thế ngồi khác nhau.

## Cấu trúc Thư mục

```
data_collection_video/
├── videos/                      # Thư mục chứa video của 9 tư thế
│   ├── Leaning_backward/
│   ├── Leaning_forward/
│   ├── Leaning_left/
│   ├── Leaning_right/
│   ├── Left_leg_crossed/
│   ├── Right_leg_crossed/
│   ├── Sitting_at_front_edge/
│   ├── Sitting_upright/
│   └── Upper_body_hunched/
├── extract_keypoints.py         # Trích xuất keypoints từ video
├── train_model.py               # Train model Random Forest
├── test_model.py                # Test model real-time
└── requirements.txt             # Dependencies
```

## Cài đặt

1. Cài đặt các thư viện cần thiết:
```bash
pip install -r requirements.txt
```

## Hướng dẫn Sử dụng

### Bước 1: Trích xuất Keypoints từ Video

Chạy script để trích xuất pose keypoints từ tất cả video:

```bash
python extract_keypoints.py
```

**Output:**
- File `pose_data.csv` chứa 132 features (33 landmarks × 4 giá trị: x, y, z, visibility) + label
- Hiển thị số lượng frames đã xử lý cho mỗi video
- Hiển thị phân bố dữ liệu theo từng tư thế

### Bước 2: Train Model

Train Random Forest classifier với dữ liệu đã trích xuất:

```bash
python train_model.py
```

**Output:**
- File `posture_model.pkl` - Model đã train
- File `label_encoder.pkl` - Label encoder
- Hiển thị accuracy, classification report, confusion matrix
- Hiển thị top 10 features quan trọng nhất

### Bước 3: Test Model Real-time

Chạy model với webcam để dự đoán tư thế real-time:

```bash
python test_model.py
```

**Chức năng:**
- Hiển thị video từ webcam
- Vẽ pose landmarks lên người
- Dự đoán tư thế ngồi hiện tại
- Hiển thị confidence score
- Nhấn 'q' để thoát

## 9 Tư thế được Phân loại

1. **Leaning_backward** - Ngả người ra sau
2. **Leaning_forward** - Nghiêng người về phía trước
3. **Leaning_left** - Nghiêng sang trái
4. **Leaning_right** - Nghiêng sang phải
5. **Left_leg_crossed** - Bắt chéo chân trái
6. **Right_leg_crossed** - Bắt chéo chân phải
7. **Sitting_at_front_edge** - Ngồi ở mép ghế
8. **Sitting_upright** - Ngồi thẳng (tư thế chuẩn)
9. **Upper_body_hunched** - Gù lưng

## Thông tin Kỹ thuật

### MediaPipe Pose
- 33 pose landmarks
- Mỗi landmark có 4 giá trị: x, y, z, visibility
- Tổng cộng: 132 features

### Random Forest Classifier
- 100 decision trees
- Max depth: 20
- Train/test split: 80/20
- Stratified sampling để đảm bảo cân bằng classes

## Lưu ý

- Đảm bảo webcam hoạt động tốt khi chạy `test_model.py`
- Ánh sáng tốt sẽ giúp MediaPipe detect pose chính xác hơn
- Nên có ít nhất 100+ frames cho mỗi tư thế để model train tốt
- Model hoạt động tốt nhất khi người ngồi trong khung hình đầy đủ
