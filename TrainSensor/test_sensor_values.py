import numpy as np
import joblib

# Giá trị cảm biến cần test
sensor_values = {
    "sensor1": 4095,
    "sensor2": 4094.4,
    "sensor3": 4093.01,
    "sensor4": 4095,
    "sensor5": 47.87,
    "sensor6": 36.25,
    "sensor7": 51.9
}

print("="*60)
print("NHẬN DIỆN TƯ THẾ TỪ GIÁ TRỊ CẢM BIẾN")
print("="*60)

# Load model và label encoder
try:
    model = joblib.load('9posture_recognition_model.pkl')
    label_enc = joblib.load('9label_encoder.pkl')
    print("✓ Đã load model thành công!")
except FileNotFoundError as e:
    print(f"✗ Lỗi: Không tìm thấy file model. Vui lòng chạy posture_recognition.py trước.")
    print(f"   Chi tiết: {e}")
    exit(1)

# Chuẩn bị input data
input_data = np.array([[
    sensor_values["sensor1"],
    sensor_values["sensor2"],
    sensor_values["sensor3"],
    sensor_values["sensor4"],
    sensor_values["sensor5"],
    sensor_values["sensor6"],
    sensor_values["sensor7"]
]])

# Dự đoán
prediction = model.predict(input_data)
posture = label_enc.inverse_transform(prediction)[0]

# Lấy xác suất cho tất cả các tư thế
probabilities = model.predict_proba(input_data)[0]
confidence = probabilities.max() * 100

# Hiển thị kết quả
print(f"\nGiá trị cảm biến đầu vào:")
print(f"{'─'*60}")
for sensor_name, value in sensor_values.items():
    print(f"   {sensor_name}: {value:>10.2f}")

print(f"\n{'─'*60}")
print(f"Tư thế nhận diện: {posture}")
print(f"Độ tin cậy:       {confidence:.2f}%")
print(f"{'─'*60}")

# Hiển thị xác suất cho tất cả các tư thế
print(f"\nXác suất cho tất cả các tư thế:")
print(f"{'─'*60}")
posture_probs = list(zip(label_enc.classes_, probabilities * 100))
posture_probs.sort(key=lambda x: x[1], reverse=True)

for posture_name, prob in posture_probs:
    bar_length = int(prob / 2)  # Scale to 50 chars max
    bar = "█" * bar_length
    marker = " ← NHẬN DIỆN" if posture_name == posture else ""
    print(f"   {posture_name:20s} {prob:6.2f}% {bar}{marker}")

print("="*60)
