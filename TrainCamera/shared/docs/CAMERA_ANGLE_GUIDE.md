# Camera Angle Evaluation Guide

## Mục đích

Tool `evaluate_camera_angle.py` giúp bạn tìm góc camera tốt nhất cho phân loại tư thế ngồi.

## Cách sử dụng

```bash
python3 evaluate_camera_angle.py
```

## Metrics đánh giá

Tool sẽ phân tích 5 metrics quan trọng:

### 1. **Visibility** (0-1)
- Độ rõ nét của các landmarks
- Tốt: > 0.8
- Cần cải thiện ánh sáng nếu < 0.8

### 2. **Variance** 
- Độ phân tán vị trí landmarks
- Cao hơn = phân biệt tư thế tốt hơn

### 3. **Asymmetry Sensitivity** (0-1)
- Khả năng phát hiện nghiêng trái/phải
- Tốt: > 0.3
- Góc từ trên: thường < 0.2 (kém)

### 4. **Depth Range**
- Độ sâu 3D của pose
- Tốt: > 0.2
- Góc nghiêng 30-45° cho depth tốt

### 5. **Angle Quality**
- Chất lượng đo góc lưng, hông
- Tốt: > 0.3

## Scoring

- **75-100**: EXCELLENT ✅ - Sẵn sàng train
- **60-74**: GOOD ✓ - Chấp nhận được
- **40-59**: FAIR ⚠ - Nên điều chỉnh
- **0-39**: POOR ❌ - Cần đổi góc

## Khuyến nghị vị trí camera

### ❌ Góc KHÔNG NÊN (hiện tại của bạn)
```
     [Camera]
        ↓ (từ trên xuống)
      [👤]
```
- Score: thường 30-50
- Asymmetry sensitivity thấp
- Khó phân biệt upright vs leaning

### ✅ Góc TỐT NHẤT
```
        [Camera]
           ↘ 30-45°
    ┌─────────────┐
    │   Monitor   │
    └─────────────┘
         [👤]  
```
**Vị trí:** Phía sau-bên cạnh, cao hơn đầu
- Score: thường 70-90
- Thấy rõ: vai, lưng, hông, chân
- Phân biệt tốt tất cả tư thế

### ✓ Góc CHẤP NHẬN ĐƯỢC
```
    [Camera]
       ↓ 45°
    [👤] ← (từ bên cạnh)
```
**Vị trí:** Bên cạnh, góc 45°
- Score: thường 60-75
- Tốt cho forward/backward lean
- Kém hơn cho left/right lean

## Thao tác

- **'s'**: Lưu score hiện tại
- **'q'**: Thoát

## Workflow khuyến nghị

1. Chạy tool với góc camera hiện tại
2. Ghi nhận score
3. Thử các góc khác nhau:
   - Di chuyển camera lên/xuống
   - Xoay camera trái/phải
   - Thay đổi khoảng cách
4. Chọn vị trí có score cao nhất (>70)
5. Thu thập lại data training với góc mới
6. Train lại model

## Lưu ý

- Đảm bảo ánh sáng tốt
- Toàn bộ người phải trong khung hình
- Không bị che khuất bởi bàn/ghế
