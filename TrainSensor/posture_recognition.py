import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.preprocessing import LabelEncoder
import joblib
import warnings
warnings.filterwarnings('ignore')

# Đọc dữ liệu
print("Đang đọc dữ liệu...")
df = pd.read_csv('9posturedatasensor4500line.csv')

# Loại bỏ các dòng trống
df = df.dropna(subset=['Sensor1', 'Sensor2', 'Sensor3', 'Sensor4', 'Sensor5', 'Sensor6', 'Sensor7', 'Label'])

# Chuẩn bị dữ liệu
print(f"Tổng số mẫu: {len(df)}")
print(f"\nPhân bố các tư thế:")
print(df['Label'].value_counts())

# Tách features và labels (7 cảm biến)
X = df[['Sensor1', 'Sensor2', 'Sensor3', 'Sensor4', 'Sensor5', 'Sensor6', 'Sensor7']].values
y = df['Label'].values

# Encode labels
le = LabelEncoder()
y_encoded = le.fit_transform(y)

print(f"\nSố tư thế: {len(le.classes_)}")
print(f"Các lớp tư thế: {le.classes_}")

# Chia dữ liệu train/test (80/20)
X_train, X_test, y_train, y_test = train_test_split(
    X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
)

print(f"\nSố mẫu train: {len(X_train)}")
print(f"Số mẫu test: {len(X_test)}")

# Train RandomForest
print("\nĐang train Random Forest Classifier...")
rf_model = RandomForestClassifier(
    n_estimators=150,  # Tăng số cây vì có thêm features và classes
    max_depth=25,
    min_samples_split=4,
    min_samples_leaf=2,
    random_state=42,
    n_jobs=-1
)

rf_model.fit(X_train, y_train)

# Dự đoán
y_pred_train = rf_model.predict(X_train)
y_pred_test = rf_model.predict(X_test)

# Đánh giá
train_accuracy = accuracy_score(y_train, y_pred_train)
test_accuracy = accuracy_score(y_test, y_pred_test)

print(f"\n{'='*60}")
print(f"KẾT QUẢ ĐÁNH GIÁ MODEL")
print(f"{'='*60}")
print(f"Độ chính xác trên tập train: {train_accuracy*100:.2f}%")
print(f"Độ chính xác trên tập test:  {test_accuracy*100:.2f}%")
print(f"{'='*60}")

# Classification Report
print("\nBáo cáo chi tiết:")
print(classification_report(y_test, y_pred_test, target_names=le.classes_))

# Feature Importance
feature_importance = pd.DataFrame({
    'Feature': ['Sensor1', 'Sensor2', 'Sensor3', 'Sensor4', 'Sensor5', 'Sensor6', 'Sensor7'],
    'Importance': rf_model.feature_importances_
}).sort_values('Importance', ascending=False)

print("\nTầm quan trọng của các cảm biến:")
print(feature_importance)

# Lưu model và label encoder
print("\nĐang lưu model...")
joblib.dump(rf_model, '9posture_recognition_model.pkl')
joblib.dump(le, '9label_encoder.pkl')
print("✓ Model đã được lưu: 9posture_recognition_model.pkl")
print("✓ Label encoder đã được lưu: 9label_encoder.pkl")

# ==================== VISUALIZATION ====================
plt.style.use('seaborn-v0_8-darkgrid')
fig = plt.figure(figsize=(18, 12))

# 1. Confusion Matrix
plt.subplot(2, 3, 1)
cm = confusion_matrix(y_test, y_pred_test)
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
            xticklabels=le.classes_, yticklabels=le.classes_,
            cbar_kws={'label': 'Số mẫu'})
plt.title('Ma trận nhầm lẫn (Confusion Matrix)', fontsize=14, fontweight='bold')
plt.ylabel('Nhãn thực tế')
plt.xlabel('Nhãn dự đoán')
plt.xticks(rotation=45, ha='right', fontsize=8)
plt.yticks(rotation=0, fontsize=8)

# 2. Accuracy Comparison
plt.subplot(2, 3, 2)
accuracies = [train_accuracy * 100, test_accuracy * 100]
colors = ['#2ecc71', '#3498db']
bars = plt.bar(['Train', 'Test'], accuracies, color=colors, alpha=0.8, edgecolor='black')
plt.ylabel('Độ chính xác (%)', fontweight='bold')
plt.title('So sánh độ chính xác', fontsize=14, fontweight='bold')
plt.ylim([0, 105])
for i, bar in enumerate(bars):
    height = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2., height,
             f'{accuracies[i]:.2f}%',
             ha='center', va='bottom', fontweight='bold', fontsize=12)
plt.grid(axis='y', alpha=0.3)

# 3. Feature Importance
plt.subplot(2, 3, 3)
colors_feat = plt.cm.viridis(np.linspace(0.3, 0.9, len(feature_importance)))
bars = plt.barh(feature_importance['Feature'], 
                feature_importance['Importance'], 
                color=colors_feat, edgecolor='black')
plt.xlabel('Tầm quan trọng', fontweight='bold')
plt.title('Tầm quan trọng của các cảm biến', fontsize=14, fontweight='bold')
plt.grid(axis='x', alpha=0.3)
for i, bar in enumerate(bars):
    width = bar.get_width()
    plt.text(width, bar.get_y() + bar.get_height()/2.,
             f'{width:.3f}',
             ha='left', va='center', fontweight='bold', fontsize=10)

# 4. Phân bố dữ liệu theo tư thế
plt.subplot(2, 3, 4)
posture_counts = df['Label'].value_counts()
colors_posture = plt.cm.Set3(np.linspace(0, 1, len(posture_counts)))
bars = plt.bar(range(len(posture_counts)), posture_counts.values, 
               color=colors_posture, edgecolor='black', alpha=0.8)
plt.xticks(range(len(posture_counts)), posture_counts.index, rotation=45, ha='right', fontsize=8)
plt.ylabel('Số mẫu', fontweight='bold')
plt.title('Phân bố dữ liệu theo tư thế', fontsize=14, fontweight='bold')
plt.grid(axis='y', alpha=0.3)
for bar in bars:
    height = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2., height,
             f'{int(height)}',
             ha='center', va='bottom', fontweight='bold', fontsize=9)

# 5. Learning Curve
plt.subplot(2, 3, 5)
train_sizes = np.linspace(0.1, 1.0, 10)
train_scores = []
test_scores = []

for size in train_sizes:
    n_samples = int(len(X_train) * size)
    if n_samples < 10:
        continue
    
    X_subset = X_train[:n_samples]
    y_subset = y_train[:n_samples]
    
    temp_model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    temp_model.fit(X_subset, y_subset)
    
    train_scores.append(temp_model.score(X_subset, y_subset) * 100)
    test_scores.append(temp_model.score(X_test, y_test) * 100)

plt.plot(train_sizes[:len(train_scores)], train_scores, 'o-', 
         color='#2ecc71', linewidth=2, markersize=8, label='Train')
plt.plot(train_sizes[:len(test_scores)], test_scores, 's-', 
         color='#3498db', linewidth=2, markersize=8, label='Test')
plt.xlabel('Tỷ lệ dữ liệu train', fontweight='bold')
plt.ylabel('Độ chính xác (%)', fontweight='bold')
plt.title('Đường cong học (Learning Curve)', fontsize=14, fontweight='bold')
plt.legend(loc='lower right')
plt.grid(True, alpha=0.3)
plt.ylim([0, 105])

# 6. Precision, Recall, F1-Score
plt.subplot(2, 3, 6)
from sklearn.metrics import precision_recall_fscore_support

precision, recall, f1, _ = precision_recall_fscore_support(
    y_test, y_pred_test, average=None
)

x = np.arange(len(le.classes_))
width = 0.25

plt.bar(x - width, precision, width, label='Precision', color='#e74c3c', alpha=0.8, edgecolor='black')
plt.bar(x, recall, width, label='Recall', color='#3498db', alpha=0.8, edgecolor='black')
plt.bar(x + width, f1, width, label='F1-Score', color='#2ecc71', alpha=0.8, edgecolor='black')

plt.xlabel('Tư thế', fontweight='bold')
plt.ylabel('Điểm số', fontweight='bold')
plt.title('Precision, Recall, F1-Score theo tư thế', fontsize=14, fontweight='bold')
plt.xticks(x, le.classes_, rotation=45, ha='right', fontsize=8)
plt.legend()
plt.grid(axis='y', alpha=0.3)
plt.ylim([0, 1.1])

plt.tight_layout()
plt.savefig('9posture_recognition_analysis.png', dpi=300, bbox_inches='tight')
print("\n✓ Biểu đồ đã được lưu: posture_recognition_analysis.png")
plt.show()

# ==================== HÀM NHẬN DIỆN TƯ THẾ ====================
def predict_posture(sensor1, sensor2, sensor3, sensor4, sensor5, sensor6, sensor7):
    """
    Nhận diện tư thế từ giá trị 7 cảm biến
    
    Parameters:
    -----------
    sensor1-7: float
        Giá trị từ 7 cảm biến áp lực
    
    Returns:
    --------
    str: Tên tư thế được nhận diện
    """
    # Load model và label encoder
    model = joblib.load('9posture_recognition_model.pkl')
    label_enc = joblib.load('9label_encoder.pkl')
    
    # Chuẩn bị input
    input_data = np.array([[sensor1, sensor2, sensor3, sensor4, sensor5, sensor6, sensor7]])
    
    # Dự đoán
    prediction = model.predict(input_data)
    posture = label_enc.inverse_transform(prediction)[0]
    
    # Lấy xác suất
    probabilities = model.predict_proba(input_data)[0]
    confidence = probabilities.max() * 100
    
    print(f"\n{'='*60}")
    print(f"NHẬN DIỆN TƯ THẾ")
    print(f"{'='*60}")
    print(f"Giá trị cảm biến:")
    print(f"   Sensor1: {sensor1:>8.2f}")
    print(f"   Sensor2: {sensor2:>8.2f}")
    print(f"   Sensor3: {sensor3:>8.2f}")
    print(f"   Sensor4: {sensor4:>8.2f}")
    print(f"   Sensor5: {sensor5:>8.2f}")
    print(f"   Sensor6: {sensor6:>8.2f}")
    print(f"   Sensor7: {sensor7:>8.2f}")
    print(f"\nTư thế nhận diện: {posture}")
    print(f"Độ tin cậy: {confidence:.2f}%")
    print(f"{'='*60}")
    
    return posture

# ==================== DEMO ====================
print("\n" + "="*60)
print("DEMO NHẬN DIỆN TƯ THẾ")
print("="*60)

# Test với một số mẫu từ tập test
print("\nTest với 5 mẫu ngẫu nhiên từ tập test:")
test_indices = np.random.choice(len(X_test), min(5, len(X_test)), replace=False)

for idx in test_indices:
    sensor_values = X_test[idx]
    actual_posture = le.inverse_transform([y_test[idx]])[0]
    predicted = predict_posture(*sensor_values)
    print(f"Tư thế thực tế: {actual_posture}")
    print(f"Kết quả: {'✓ ĐÚNG' if predicted == actual_posture else '✗ SAI'}\n")

print("\n" + "="*60)
print("Hoàn thành! Bạn có thể sử dụng hàm predict_posture() để nhận diện tư thế.")
print(f"Model nhận diện {len(le.classes_)} tư thế với 9 cảm biến.")
print("="*60)