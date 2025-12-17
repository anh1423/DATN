#!/usr/bin/env python3
"""
Extract pose keypoints from videos using YOLOv8-Pose
Processes all videos in the videos/ directory and saves keypoints to CSV
Uses pretrained YOLOv8 for better accuracy and Pi 5 compatibility
"""

import cv2
import pandas as pd
import numpy as np
from pathlib import Path
from ultralytics import YOLO

# YOLOv8-Pose has 17 keypoints (COCO format)
# 0: nose, 1-2: eyes, 3-4: ears, 5-6: shoulders, 7-8: elbows, 9-10: wrists,
# 11-12: hips, 13-14: knees, 15-16: ankles

# Relevant keypoints for sitting posture (exclude arms/hands)
RELEVANT_KEYPOINTS = [
    0,   # nose
    1, 2,  # eyes
    3, 4,  # ears
    5, 6,  # shoulders
    11, 12,  # hips
    13, 14,  # knees
    15, 16,  # ankles
]

def calculate_angle(p1, p2, p3):
    """Calculate angle between three points (in degrees)"""
    v1 = np.array([p1[0] - p2[0], p1[1] - p2[1]])
    v2 = np.array([p3[0] - p2[0], p3[1] - p2[1]])
    
    cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-6)
    angle = np.arccos(np.clip(cos_angle, -1.0, 1.0))
    return np.degrees(angle)

def calculate_distance(p1, p2):
    """Calculate Euclidean distance between two points"""
    return np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

def extract_derived_features(keypoints):
    """
    Extract derived features from keypoints
    These features are more robust to camera angles
    
    Args:
        keypoints: numpy array of shape (17, 2) - YOLOv8 keypoints
    """
    features = {}
    
    # Get key landmarks (YOLOv8 indices)
    nose = keypoints[0]
    left_shoulder = keypoints[5]
    right_shoulder = keypoints[6]
    left_hip = keypoints[11]
    right_hip = keypoints[12]
    left_knee = keypoints[13]
    right_knee = keypoints[14]
    left_ankle = keypoints[15]
    right_ankle = keypoints[16]
    
    # Calculate center points
    shoulder_center = [(left_shoulder[0] + right_shoulder[0]) / 2,
                       (left_shoulder[1] + right_shoulder[1]) / 2]
    hip_center = [(left_hip[0] + right_hip[0]) / 2,
                  (left_hip[1] + right_hip[1]) / 2]
    
    # 1. Angles (important for posture)
    features['back_angle'] = calculate_angle(nose, shoulder_center, hip_center)
    features['left_knee_angle'] = calculate_angle(left_hip, left_knee, left_ankle)
    features['right_knee_angle'] = calculate_angle(right_hip, right_knee, right_ankle)
    features['left_hip_angle'] = calculate_angle(left_shoulder, left_hip, left_knee)
    features['right_hip_angle'] = calculate_angle(right_shoulder, right_hip, right_knee)
    
    # 2. Distances (normalized by torso length)
    torso_length = calculate_distance(shoulder_center, hip_center) + 1e-6
    
    features['nose_to_shoulder_dist'] = calculate_distance(nose, shoulder_center) / torso_length
    features['shoulder_width'] = calculate_distance(left_shoulder, right_shoulder) / torso_length
    features['hip_width'] = calculate_distance(left_hip, right_hip) / torso_length
    
    # 3. Asymmetry features (detect leaning)
    features['shoulder_y_diff'] = abs(left_shoulder[1] - right_shoulder[1])
    features['shoulder_x_diff'] = abs(left_shoulder[0] - right_shoulder[0])
    features['hip_y_diff'] = abs(left_hip[1] - right_hip[1])
    features['hip_x_diff'] = abs(left_hip[0] - right_hip[0])
    
    # 4. Relative positions (detect forward/backward lean)
    features['nose_shoulder_y_diff'] = nose[1] - shoulder_center[1]
    features['shoulder_hip_y_diff'] = shoulder_center[1] - hip_center[1]
    
    # 5. Leg positions (detect crossed legs)
    features['knee_distance'] = calculate_distance(left_knee, right_knee) / torso_length
    features['ankle_distance'] = calculate_distance(left_ankle, right_ankle) / torso_length
    
    # 6. Ratios
    features['knee_ankle_ratio'] = features['knee_distance'] / (features['ankle_distance'] + 1e-6)
    features['shoulder_hip_ratio'] = features['shoulder_width'] / (features['hip_width'] + 1e-6)
    
    return features

def extract_keypoints_from_video(video_path, label, model):
    """
    Extract pose keypoints from a single video file using YOLOv8-Pose
    
    Args:
        video_path: Path to video file
        label: Posture label for this video
        model: YOLOv8-Pose model instance
        
    Returns:
        List of dictionaries containing keypoints and label
    """
    data = []
    
    cap = cv2.VideoCapture(str(video_path))
    frame_count = 0
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        # Run YOLOv8-Pose inference
        results = model(frame, verbose=False)
        
        # Check if any person detected
        if len(results[0].keypoints) > 0:
            # Get keypoints (17, 2) - x, y coordinates
            keypoints = results[0].keypoints.xy[0].cpu().numpy()
            
            # Check if keypoints are valid
            if keypoints.shape[0] == 17:
                row = {}
                
                # Extract raw keypoints (only relevant ones)
                for i, idx in enumerate(RELEVANT_KEYPOINTS):
                    row[f'x{idx}'] = keypoints[idx, 0]
                    row[f'y{idx}'] = keypoints[idx, 1]
                
                # Extract derived features
                derived = extract_derived_features(keypoints)
                row.update(derived)
                
                row['label'] = label
                data.append(row)
                
                frame_count += 1
    
    cap.release()
    print(f"  Processed {frame_count} frames from {video_path.name}")
    
    return data

def main():
    """Main function to process all videos and save to CSV"""
    
    # Define base directory
    base_dir = Path(__file__).parent
    videos_dir = base_dir.parent / 'shared' / 'videos'
    
    if not videos_dir.exists():
        print(f"Error: Videos directory not found at {videos_dir}")
        return
    
    # Load YOLOv8-Pose model
    print("Loading YOLOv8-Pose model...")
    model = YOLO(base_dir / 'yolov8n-pose.pt')  # Nano version for speed
    print("Model loaded successfully!")
    
    # Get all posture folders
    posture_folders = [f for f in videos_dir.iterdir() if f.is_dir()]
    
    if not posture_folders:
        print("Error: No posture folders found in videos directory")
        return
    
    print(f"\nFound {len(posture_folders)} posture folders:")
    for folder in posture_folders:
        print(f"  - {folder.name}")
    
    # Collect all data
    all_data = []
    
    # Process each posture folder
    for posture_folder in posture_folders:
        label = posture_folder.name
        print(f"\nProcessing posture: {label}")
        
        # Get all video files in this folder
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.MP4', '.AVI', '.MOV', '.MKV']
        video_files = [f for f in posture_folder.iterdir() 
                      if f.is_file() and f.suffix in video_extensions]
        
        if not video_files:
            print(f"  Warning: No video files found in {posture_folder.name}")
            continue
        
        # Process each video
        for video_file in video_files:
            print(f"  Processing: {video_file.name}")
            video_data = extract_keypoints_from_video(video_file, label, model)
            all_data.extend(video_data)
    
    # Convert to DataFrame and save to CSV
    if all_data:
        df = pd.DataFrame(all_data)
        output_file = base_dir / 'pose_data_yolo.csv'
        df.to_csv(output_file, index=False)
        
        num_features = len(df.columns) - 1  # Exclude label column
        
        print(f"\n{'='*60}")
        print(f"Success! Extracted {len(df)} frames from all videos")
        print(f"Features: {num_features} total")
        print(f"  - {len(RELEVANT_KEYPOINTS) * 2} raw features (13 keypoints × 2 values)")
        print(f"  - {num_features - len(RELEVANT_KEYPOINTS) * 2} derived features")
        print(f"Using: YOLOv8-Pose (better accuracy than MediaPipe)")
        print(f"Data saved to: {output_file}")
        print(f"\nDataset summary:")
        print(df['label'].value_counts().sort_index())
        print(f"{'='*60}")
    else:
        print("\nError: No data extracted from videos")

if __name__ == "__main__":
    main()
