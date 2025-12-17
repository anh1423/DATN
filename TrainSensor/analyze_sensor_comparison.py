import pandas as pd
import numpy as np

# Giá trị cảm biến cần test
test_values = {
    "Sensor1": 4095,
    "Sensor2": 4094.4,
    "Sensor3": 4093.01,
    "Sensor4": 4095,
    "Sensor5": 47.87,
    "Sensor6": 36.25,
    "Sensor7": 51.9
}

print("="*80)
print("PHÂN TÍCH SO SÁNH GIÁ TRỊ CẢM BIẾN")
print("="*80)

# Đọc dữ liệu
df = pd.read_csv('9posturedatasensor4500line.csv')
df = df.dropna(subset=['Sensor1', 'Sensor2', 'Sensor3', 'Sensor4', 'Sensor5', 'Sensor6', 'Sensor7', 'Label'])

print(f"\nGiá trị test của bạn:")
print("─"*80)
for sensor, value in test_values.items():
    print(f"   {sensor}: {value:>10.2f}")

# Tính khoảng cách Euclidean với từng mẫu
def euclidean_distance(row):
    dist = 0
    for sensor in ['Sensor1', 'Sensor2', 'Sensor3', 'Sensor4', 'Sensor5', 'Sensor6', 'Sensor7']:
        dist += (row[sensor] - test_values[sensor])**2
    return np.sqrt(dist)

df['distance'] = df.apply(euclidean_distance, axis=1)

# Tìm 10 mẫu gần nhất
closest_samples = df.nsmallest(10, 'distance')

print(f"\n{'='*80}")
print("10 MẪU GẦN NHẤT TRONG DỮ LIỆU TRAINING:")
print("="*80)

for idx, (i, row) in enumerate(closest_samples.iterrows(), 1):
    print(f"\n#{idx} - Tư thế: {row['Label']} (Khoảng cách: {row['distance']:.2f})")
    print("─"*80)
    print(f"   Sensor1: {row['Sensor1']:>10.2f}  (Chênh lệch: {abs(row['Sensor1'] - test_values['Sensor1']):>8.2f})")
    print(f"   Sensor2: {row['Sensor2']:>10.2f}  (Chênh lệch: {abs(row['Sensor2'] - test_values['Sensor2']):>8.2f})")
    print(f"   Sensor3: {row['Sensor3']:>10.2f}  (Chênh lệch: {abs(row['Sensor3'] - test_values['Sensor3']):>8.2f})")
    print(f"   Sensor4: {row['Sensor4']:>10.2f}  (Chênh lệch: {abs(row['Sensor4'] - test_values['Sensor4']):>8.2f})")
    print(f"   Sensor5: {row['Sensor5']:>10.2f}  (Chênh lệch: {abs(row['Sensor5'] - test_values['Sensor5']):>8.2f})")
    print(f"   Sensor6: {row['Sensor6']:>10.2f}  (Chênh lệch: {abs(row['Sensor6'] - test_values['Sensor6']):>8.2f})")
    print(f"   Sensor7: {row['Sensor7']:>10.2f}  (Chênh lệch: {abs(row['Sensor7'] - test_values['Sensor7']):>8.2f})")

# Thống kê tư thế trong 10 mẫu gần nhất
print(f"\n{'='*80}")
print("THỐNG KÊ TƯ THẾ TRONG 10 MẪU GẦN NHẤT:")
print("="*80)
posture_counts = closest_samples['Label'].value_counts()
for posture, count in posture_counts.items():
    percentage = (count / len(closest_samples)) * 100
    print(f"   {posture:25s}: {count:2d} mẫu ({percentage:5.1f}%)")

# So sánh trung bình giá trị của Learning_forward và Sitting_at_front_edge
print(f"\n{'='*80}")
print("SO SÁNH TRUNG BÌNH GIÁ TRỊ CẢM BIẾN:")
print("="*80)

learning_forward = df[df['Label'] == 'Learning_forward']
sitting_front = df[df['Label'] == 'Sitting_at_front_edge']

print(f"\n{'Cảm biến':<12} {'Giá trị test':>12} {'Learning_forward':>18} {'Sitting_front':>18} {'Gần hơn':>12}")
print("─"*80)

for sensor in ['Sensor1', 'Sensor2', 'Sensor3', 'Sensor4', 'Sensor5', 'Sensor6', 'Sensor7']:
    test_val = test_values[sensor]
    lf_mean = learning_forward[sensor].mean()
    sf_mean = sitting_front[sensor].mean()
    
    lf_diff = abs(test_val - lf_mean)
    sf_diff = abs(test_val - sf_mean)
    
    closer = "Learning_fwd" if lf_diff < sf_diff else "Sitting_front"
    
    print(f"{sensor:<12} {test_val:>12.2f} {lf_mean:>18.2f} {sf_mean:>18.2f} {closer:>12}")

# Tính khoảng cách trung bình
lf_distances = []
sf_distances = []

for sensor in ['Sensor1', 'Sensor2', 'Sensor3', 'Sensor4', 'Sensor5', 'Sensor6', 'Sensor7']:
    lf_distances.append((test_values[sensor] - learning_forward[sensor].mean())**2)
    sf_distances.append((test_values[sensor] - sitting_front[sensor].mean())**2)

lf_total_dist = np.sqrt(sum(lf_distances))
sf_total_dist = np.sqrt(sum(sf_distances))

print(f"\n{'─'*80}")
print(f"Khoảng cách Euclidean đến trung bình Learning_forward:    {lf_total_dist:.2f}")
print(f"Khoảng cách Euclidean đến trung bình Sitting_at_front_edge: {sf_total_dist:.2f}")
print(f"\nGần hơn với: {'Learning_forward' if lf_total_dist < sf_total_dist else 'Sitting_at_front_edge'}")
print("="*80)
