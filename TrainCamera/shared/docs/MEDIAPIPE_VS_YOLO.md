# MediaPipe vs YOLOv8 - File Organization

## Files Structure

### MediaPipe Version
```
extract_keypoints_mediapipe.py  → pose_data_mediapipe.csv
train_model_mediapipe.py        → posture_model_mediapipe.pkl
                                → label_encoder_mediapipe.pkl
                                → evaluation_plots_mediapipe/
test_model_mediapipe.py         (uses posture_model_mediapipe.pkl)
```

### YOLOv8 Version
```
extract_keypoints_yolo.py       → pose_data.csv
train_model.py                  → posture_model.pkl
                                → label_encoder.pkl
                                → evaluation_plots/
test_model_yolo.py              (uses posture_model.pkl)
```

---

## Workflow

### Option 1: MediaPipe Pipeline

```bash
# Step 1: Extract keypoints with MediaPipe
python3 extract_keypoints_mediapipe.py
# Output: pose_data_mediapipe.csv (111 features)

# Step 2: Train model
python3 train_model_mediapipe.py
# Output: posture_model_mediapipe.pkl
#         label_encoder_mediapipe.pkl
#         evaluation_plots_mediapipe/

# Step 3: Test real-time
python3 test_model_mediapipe.py
```

### Option 2: YOLOv8 Pipeline (Recommended)

```bash
# Step 1: Extract keypoints with YOLOv8
python3 extract_keypoints_yolo.py
# Output: pose_data.csv (46 features)

# Step 2: Train model
python3 train_model.py
# Output: posture_model.pkl
#         label_encoder.pkl
#         evaluation_plots/

# Step 3: Test real-time
python3 test_model_yolo.py
```

---

## Comparison

| Feature | MediaPipe | YOLOv8 |
|---------|-----------|--------|
| Keypoints | 33 (use 21) | 17 (use 13) |
| Raw features | 84 | 26 |
| Derived features | 27 | 20 |
| **Total features** | **111** | **46** |
| Accuracy | Medium | High |
| Speed | ~20 FPS | ~35 FPS |
| Model size | ~20MB | ~6MB |
| Pi 5 ready | ⚠️ | ✅ |

---

## Important Notes

> [!IMPORTANT]
> - **NO FLIP**: Both test scripts now have `cv2.flip()` disabled to match training data
> - **Separate models**: MediaPipe and YOLOv8 use different model files
> - **Cannot mix**: Don't use MediaPipe model with YOLOv8 test or vice versa

> [!TIP]
> **Recommended**: Use YOLOv8 for better accuracy and Pi 5 deployment

---

## Quick Commands

### Clean all data
```bash
rm -f pose_data*.csv posture_model*.pkl label_encoder*.pkl
rm -rf evaluation_plots*
```

### Run MediaPipe pipeline
```bash
python3 extract_keypoints_mediapipe.py && \
python3 train_model_mediapipe.py && \
python3 test_model_mediapipe.py
```

### Run YOLOv8 pipeline
```bash
python3 extract_keypoints_yolo.py && \
python3 train_model.py && \
python3 test_model_yolo.py
```
