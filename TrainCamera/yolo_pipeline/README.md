# YOLO Pipeline

This folder contains all code and models for the YOLOv8-based posture classification pipeline.

## Contents

### Scripts
- **`extract_keypoints_yolo.py`** - Extract pose keypoints from videos using YOLOv8-Pose
- **`train_model_yolo_randomforest.py`** - Train Random Forest classifier
- **`test_model_yolo.py`** - Test model on webcam feed with FPS display

### Data & Models
- **`pose_data_yolo.csv`** - Extracted keypoint data (~27 MB)
- **`posture_model_yolo_randomforest.pkl`** - Trained Random Forest model (~12 MB)
- **`label_encoder_yolo_randomforest.pkl`** - Label encoder
- **`yolov8n-pose.pt`** - YOLOv8 Nano pose estimation weights (~6.5 MB)
- **`evaluation_plots_yolo_randomforest/`** - Model evaluation visualizations

## Usage

### 1. Extract Keypoints from Videos
```bash
cd /home/anh/DATN/TrainCamera/yolo_pipeline
python3 extract_keypoints_yolo.py
```
This will process all videos in `../shared/videos/` and generate `pose_data_yolo.csv`.

### 2. Train Model
```bash
python3 train_model_yolo_randomforest.py
```
This will train a Random Forest classifier and save the model files.

### 3. Test Model
```bash
python3 test_model_yolo.py
```
Press 'q' to quit the webcam feed.

## Features

- **17 keypoints** from YOLOv8-Pose (COCO format)
- **51 raw features** (17 keypoints × 3 values: x, y, confidence)
- **Fast inference** - YOLOv8 Nano is optimized for speed
- **Real-time FPS display** - Monitor performance during testing

## Comparison with MediaPipe

| Feature | YOLO Pipeline | MediaPipe Pipeline |
|---------|---------------|-------------------|
| Model Size | ~12 MB | ~44 MB |
| Keypoints | 17 | 21 |
| Features | 51 | 111 |
| Speed | Faster | Slower |
| Accuracy | Good | Better |

## Dependencies

See `../shared/requirements.txt` for required packages.
