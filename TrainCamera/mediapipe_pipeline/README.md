# MediaPipe Pipeline

This folder contains all code and models for the MediaPipe-based posture classification pipeline.

## Contents

### Scripts
- **`extract_keypoints_mediapipe.py`** - Extract pose keypoints from videos using MediaPipe
- **`train_model_mediapipe.py`** - Train posture classification model
- **`train_model_mediapipe_randomforest.py`** - Train Random Forest classifier with feature selection
- **`test_model_mediapipe.py`** - Test model on webcam feed
- **`test_model_mediapipe_optimized.py`** - Optimized version for Raspberry Pi deployment

### Data & Models
- **`pose_data_mediapipe.csv`** - Extracted keypoint data (~129 MB)
- **`posture_model_mediapipe_randomforest.pkl`** - Trained Random Forest model (~44 MB)
- **`label_encoder_mediapipe_randomforest.pkl`** - Label encoder
- **`selector_mediapipe_randomforest.pkl`** - Feature selector
- **`evaluation_plots_mediapipe_randomforest/`** - Model evaluation visualizations

## Usage

### 1. Extract Keypoints from Videos
```bash
cd /home/anh/DATN/TrainCamera/mediapipe_pipeline
python3 extract_keypoints_mediapipe.py
```
This will process all videos in `../shared/videos/` and generate `pose_data_mediapipe.csv`.

### 2. Train Model
```bash
python3 train_model_mediapipe_randomforest.py
```
This will train a Random Forest classifier and save the model files.

### 3. Test Model
```bash
# Standard testing
python3 test_model_mediapipe.py

# Optimized version (for Raspberry Pi)
python3 test_model_mediapipe_optimized.py
```

## Features

- **21 relevant landmarks** (excludes arms and hands)
- **111 total features**:
  - 84 raw features (21 landmarks × 4 values: x, y, z, visibility)
  - 27 derived features (angles, distances, ratios)
- **Camera angle robust** - Uses derived features for better generalization
- **Optimized for real-time** - Lightweight model suitable for edge devices

## Dependencies

See `../shared/requirements.txt` for required packages.
