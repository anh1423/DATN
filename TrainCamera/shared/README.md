# Shared Resources

This folder contains utilities, documentation, and data shared between both pipelines.

## Contents

### Utilities
- **`record_video.py`** - Record videos for training data collection
- **`check_camera.py`** - Verify camera functionality and settings
- **`evaluate_camera_angle.py`** - Evaluate optimal camera angles for posture detection
- **`requirements.txt`** - Python package dependencies

### Data
- **`videos/`** - Video dataset organized by posture type (63 videos)

### Documentation
- **`docs/README.md`** - Main project documentation
- **`docs/FILE_ORGANIZATION.md`** - File organization guide
- **`docs/CAMERA_ANGLE_GUIDE.md`** - Camera setup and positioning guide
- **`docs/MEDIAPIPE_OPTIMIZATION.md`** - MediaPipe optimization notes
- **`docs/MEDIAPIPE_VS_YOLO.md`** - Pipeline comparison
- **`docs/YOLO_MIGRATION_GUIDE.md`** - YOLO migration guide

## Usage

### Record Training Videos
```bash
cd /home/anh/DATN/TrainCamera/shared
python3 record_video.py
```

### Check Camera
```bash
python3 check_camera.py
```

### Evaluate Camera Angle
```bash
python3 evaluate_camera_angle.py
```

## Video Dataset Structure

```
videos/
├── posture_type_1/
│   ├── video1.mp4
│   ├── video2.mp4
│   └── ...
├── posture_type_2/
│   └── ...
└── ...
```

Each subfolder represents a different posture type, containing multiple video samples.

## Dependencies

Install all required packages:
```bash
pip install -r requirements.txt
```
