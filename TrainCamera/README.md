# TrainCamera - Posture Classification System

A dual-pipeline posture classification system using MediaPipe and YOLOv8 for real-time sitting posture detection.

## Project Structure

```
TrainCamera/
├── mediapipe_pipeline/     # MediaPipe-based posture classification
│   ├── extract_keypoints_mediapipe.py
│   ├── train_model_mediapipe_randomforest.py
│   ├── test_model_mediapipe.py
│   ├── test_model_mediapipe_optimized.py
│   ├── pose_data_mediapipe.csv
│   ├── posture_model_mediapipe_randomforest.pkl
│   └── README.md
│
├── yolo_pipeline/          # YOLOv8-based posture classification
│   ├── extract_keypoints_yolo.py
│   ├── train_model_yolo_randomforest.py
│   ├── test_model_yolo.py
│   ├── pose_data_yolo.csv
│   ├── posture_model_yolo_randomforest.pkl
│   ├── yolov8n-pose.pt
│   └── README.md
│
└── shared/                 # Shared utilities and resources
    ├── record_video.py
    ├── check_camera.py
    ├── evaluate_camera_angle.py
    ├── requirements.txt
    ├── videos/
    ├── docs/
    └── README.md
```

## Quick Start

### 1. Install Dependencies
```bash
cd TrainCamera/shared
pip install -r requirements.txt
```

### 2. Record Training Videos (Optional)
```bash
python3 record_video.py
```

### 3. Choose Your Pipeline

#### MediaPipe Pipeline (Higher Accuracy)
```bash
cd ../mediapipe_pipeline
python3 extract_keypoints_mediapipe.py
python3 train_model_mediapipe_randomforest.py
python3 test_model_mediapipe.py
```

#### YOLO Pipeline (Faster Inference)
```bash
cd ../yolo_pipeline
python3 extract_keypoints_yolo.py
python3 train_model_yolo_randomforest.py
python3 test_model_yolo.py
```

## Pipeline Comparison

| Feature | MediaPipe | YOLOv8 |
|---------|-----------|--------|
| **Accuracy** | Higher | Good |
| **Speed** | Slower | Faster |
| **Model Size** | ~44 MB | ~12 MB |
| **Keypoints** | 21 | 17 |
| **Features** | 111 | 51 |
| **Best For** | Accuracy-critical applications | Real-time, resource-constrained devices |

## Documentation

Detailed documentation is available in `shared/docs/`:
- [Main Documentation](shared/docs/README.md)
- [File Organization](shared/docs/FILE_ORGANIZATION.md)
- [Camera Setup Guide](shared/docs/CAMERA_ANGLE_GUIDE.md)
- [MediaPipe Optimization](shared/docs/MEDIAPIPE_OPTIMIZATION.md)
- [Pipeline Comparison](shared/docs/MEDIAPIPE_VS_YOLO.md)
- [YOLO Migration Guide](shared/docs/YOLO_MIGRATION_GUIDE.md)

## Features

- **Dual Pipeline Architecture** - Choose between MediaPipe and YOLOv8 based on your needs
- **Real-time Classification** - Live posture detection from webcam
- **Camera Angle Robust** - Derived features for better generalization
- **Raspberry Pi Ready** - Optimized version for edge deployment
- **Comprehensive Documentation** - Detailed guides and comparisons

## Requirements

- Python 3.7+
- OpenCV
- MediaPipe (for MediaPipe pipeline)
- Ultralytics YOLO (for YOLO pipeline)
- scikit-learn
- pandas, numpy

See `shared/requirements.txt` for complete list.

## License

[Add your license here]

## Authors

[Add your name here]
