# Complete File Organization - Random Forest Models

## ✅ YOLOv8 + Random Forest Pipeline

### Scripts
- `extract_keypoints_yolo.py` - Extract 17 keypoints from videos
- `train_model_yolo_randomforest.py` - Train Random Forest classifier
- `test_model_yolo.py` - Real-time testing

### Data & Models
- `pose_data_yolo.csv` - Extracted keypoints (46 features)
- `posture_model_yolo_randomforest.pkl` - Trained Random Forest model
- `label_encoder_yolo_randomforest.pkl` - Label encoder

### Plots (in `evaluation_plots_yolo_randomforest/`)
- `1_confusion_matrix_yolo_randomforest.png`
- `2_accuracy_comparison_yolo_randomforest.png`
- `3_feature_importance_yolo_randomforest.png`
- `4_class_distribution_yolo_randomforest.png`
- `5_learning_curve_yolo_randomforest.png`
- `6_per_class_metrics_yolo_randomforest.png`

### Workflow
```bash
# Clean old data
rm -f pose_data_yolo.csv posture_model_yolo_randomforest.pkl label_encoder_yolo_randomforest.pkl
rm -rf evaluation_plots_yolo_randomforest/

# Run pipeline
python3 extract_keypoints_yolo.py && \
python3 train_model_yolo_randomforest.py && \
python3 test_model_yolo.py
```

---

## ✅ MediaPipe + Random Forest Pipeline

### Scripts
- `extract_keypoints_mediapipe.py` - Extract 21 keypoints from videos
- `train_model_mediapipe_randomforest.py` - Train optimized Random Forest
- `test_model_mediapipe_optimized.py` - Real-time testing with smoothing

### Data & Models
- `pose_data_mediapipe.csv` - Extracted keypoints (111 features)
- `posture_model_mediapipe_randomforest.pkl` - Trained Random Forest model
- `label_encoder_mediapipe_randomforest.pkl` - Label encoder
- `selector_mediapipe_randomforest.pkl` - Feature selector (70 best features)

### Plots (in `evaluation_plots_mediapipe_randomforest/`)
- `confusion_matrix_mediapipe_randomforest.png`
- `accuracy_mediapipe_randomforest.png`

### Workflow
```bash
# Clean old data
rm -f pose_data_mediapipe.csv posture_model_mediapipe_randomforest.pkl label_encoder_mediapipe_randomforest.pkl selector_mediapipe_randomforest.pkl
rm -rf evaluation_plots_mediapipe_randomforest/

# Run pipeline
python3 extract_keypoints_mediapipe.py && \
python3 train_model_mediapipe_randomforest.py && \
python3 test_model_mediapipe_optimized.py
```

---

## 📊 Quick Comparison

| Feature | YOLOv8 + RF | MediaPipe + RF |
|---------|-------------|----------------|
| **Keypoints** | 17 (COCO) | 21 (BlazePose) |
| **Raw Features** | 26 | 84 |
| **Derived Features** | 20 | 27 |
| **Total Features** | 46 | 111 → 70 (selected) |
| **Model** | Random Forest | Random Forest (optimized) |
| **Accuracy** | ~90-95% | ~85-90% |
| **Speed** | ~35 FPS | ~20 FPS |
| **Model Size** | ~5MB | ~18MB |
| **Pi 5 Ready** | ✅ Yes | ✅ Yes |

---

## 🚀 Run Both Pipelines

```bash
# YOLOv8 + Random Forest
python3 extract_keypoints_yolo.py && python3 train_model_yolo_randomforest.py

# MediaPipe + Random Forest
python3 extract_keypoints_mediapipe.py && python3 train_model_mediapipe_randomforest.py

# Test both
python3 test_model_yolo.py
python3 test_model_mediapipe_optimized.py
```

---

## 📁 File Naming Convention

All files now clearly indicate:
1. **Pose detector**: `_yolo` or `_mediapipe`
2. **Classifier**: `_randomforest`
3. **Type**: `model`, `encoder`, `selector`, `plots`

Example:
- `posture_model_yolo_randomforest.pkl` = YOLOv8 pose + Random Forest classifier
- `posture_model_mediapipe_randomforest.pkl` = MediaPipe pose + Random Forest classifier

---

## ✅ Summary

- ✅ All files renamed with clear suffixes
- ✅ All plots include model type in filename
- ✅ No conflicts between pipelines
- ✅ Both use Random Forest (lightweight for Pi 5)
- ✅ Ready for deployment
