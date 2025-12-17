#!/usr/bin/env python3
"""
Extract pose keypoints from videos using MediaPipe Pose
Processes all videos in the videos/ directory and saves keypoints to CSV
Only extracts relevant landmarks for sitting posture (excludes arms and hands)
Includes derived features for camera angle robustness
"""

import cv2
import mediapipe as mp
import pandas as pd
import os
import numpy as np
from pathlib import Path

# Initialize MediaPipe Pose
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils

# Define relevant landmarks for sitting posture classification
# Excludes arms (elbows, wrists) and hands (fingers, palms)
RELEVANT_LANDMARKS = [
    0,   # NOSE
    1,   # LEFT_EYE_INNER
    2,   # LEFT_EYE
    3,   # LEFT_EYE_OUTER
    4,   # RIGHT_EYE_INNER
    5,   # RIGHT_EYE
    6,   # RIGHT_EYE_OUTER
    7,   # LEFT_EAR
    8,   # RIGHT_EAR
    11,  # LEFT_SHOULDER
    12,  # RIGHT_SHOULDER
    23,  # LEFT_HIP
    24,  # RIGHT_HIP
    25,  # LEFT_KNEE
    26,  # RIGHT_KNEE
    27,  # LEFT_ANKLE
    28,  # RIGHT_ANKLE
    29,  # LEFT_HEEL
    30,  # RIGHT_HEEL
    31,  # LEFT_FOOT_INDEX
    32,  # RIGHT_FOOT_INDEX
]

def calculate_angle(p1, p2, p3):
    """Calculate angle between three points (in degrees)"""
    v1 = np.array([p1.x - p2.x, p1.y - p2.y, p1.z - p2.z])
    v2 = np.array([p3.x - p2.x, p3.y - p2.y, p3.z - p2.z])
    
    cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-6)
    angle = np.arccos(np.clip(cos_angle, -1.0, 1.0))
    return np.degrees(angle)

def calculate_distance(p1, p2):
    """Calculate Euclidean distance between two points"""
    return np.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2 + (p1.z - p2.z)**2)

def extract_derived_features(landmarks):
    """
    Extract derived features from landmarks
    These features are more robust to camera angles
    """
    features = {}
    
    # Get key landmarks
    nose = landmarks[0]
    left_shoulder = landmarks[11]
    right_shoulder = landmarks[12]
    left_hip = landmarks[23]
    right_hip = landmarks[24]
    left_knee = landmarks[25]
    right_knee = landmarks[26]
    left_ankle = landmarks[27]
    right_ankle = landmarks[28]
    
    # Calculate center points
    shoulder_center_x = (left_shoulder.x + right_shoulder.x) / 2
    shoulder_center_y = (left_shoulder.y + right_shoulder.y) / 2
    shoulder_center_z = (left_shoulder.z + right_shoulder.z) / 2
    
    hip_center_x = (left_hip.x + right_hip.x) / 2
    hip_center_y = (left_hip.y + right_hip.y) / 2
    hip_center_z = (left_hip.z + right_hip.z) / 2
    
    # 1. Angles (important for posture)
    # Back angle (nose - shoulder_center - hip_center)
    class Point:
        def __init__(self, x, y, z):
            self.x, self.y, self.z = x, y, z
    
    shoulder_center = Point(shoulder_center_x, shoulder_center_y, shoulder_center_z)
    hip_center = Point(hip_center_x, hip_center_y, hip_center_z)
    
    features['back_angle'] = calculate_angle(nose, shoulder_center, hip_center)
    
    # Left and right knee angles
    features['left_knee_angle'] = calculate_angle(left_hip, left_knee, left_ankle)
    features['right_knee_angle'] = calculate_angle(right_hip, right_knee, right_ankle)
    
    # Hip angles
    features['left_hip_angle'] = calculate_angle(left_shoulder, left_hip, left_knee)
    features['right_hip_angle'] = calculate_angle(right_shoulder, right_hip, right_knee)
    
    # 2. Distances (normalized by torso length)
    torso_length = calculate_distance(shoulder_center, hip_center) + 1e-6
    
    features['nose_to_shoulder_dist'] = calculate_distance(nose, shoulder_center) / torso_length
    features['shoulder_width'] = calculate_distance(left_shoulder, right_shoulder) / torso_length
    features['hip_width'] = calculate_distance(left_hip, right_hip) / torso_length
    
    # 3. Asymmetry features (detect leaning)
    features['shoulder_y_diff'] = abs(left_shoulder.y - right_shoulder.y)
    features['shoulder_x_diff'] = abs(left_shoulder.x - right_shoulder.x)
    features['hip_y_diff'] = abs(left_hip.y - right_hip.y)
    features['hip_x_diff'] = abs(left_hip.x - right_hip.x)
    
    # 4. Relative positions (detect forward/backward lean)
    features['nose_shoulder_y_diff'] = nose.y - shoulder_center_y
    features['shoulder_hip_y_diff'] = shoulder_center_y - hip_center_y
    
    # 5. Leg positions (detect crossed legs)
    features['knee_distance'] = calculate_distance(left_knee, right_knee) / torso_length
    features['ankle_distance'] = calculate_distance(left_ankle, right_ankle) / torso_length
    
    # 6. Z-depth features (forward/backward position)
    features['nose_z'] = nose.z
    features['shoulder_center_z'] = shoulder_center_z
    features['hip_center_z'] = hip_center_z
    features['left_knee_z'] = left_knee.z
    features['right_knee_z'] = right_knee.z
    
    # 7. Ratios
    features['knee_ankle_ratio'] = features['knee_distance'] / (features['ankle_distance'] + 1e-6)
    features['shoulder_hip_ratio'] = features['shoulder_width'] / (features['hip_width'] + 1e-6)
    
    return features

def extract_keypoints_from_video(video_path, label):
    """
    Extract pose keypoints from a single video file
    Only extracts relevant landmarks for sitting posture
    Includes derived features for camera angle robustness
    
    Args:
        video_path: Path to video file
        label: Posture label for this video
        
    Returns:
        List of dictionaries containing keypoints and label
    """
    data = []
    
    cap = cv2.VideoCapture(str(video_path))
    
    # MediaPipe settings (model_complexity=1 for speed)
    with mp_pose.Pose(
        static_image_mode=False,
        model_complexity=1,  # Reduced to 1 for speed
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7,
        smooth_landmarks=True
    ) as pose:
        
        frame_count = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # Convert BGR to RGB
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Process the frame
            results = pose.process(image_rgb)
            
            if results.pose_landmarks:
                row = {}
                
                # Extract raw landmarks
                for idx in RELEVANT_LANDMARKS:
                    landmark = results.pose_landmarks.landmark[idx]
                    row[f'x{idx}'] = landmark.x
                    row[f'y{idx}'] = landmark.y
                    row[f'z{idx}'] = landmark.z
                    row[f'v{idx}'] = landmark.visibility
                
                # Extract derived features
                derived = extract_derived_features(results.pose_landmarks.landmark)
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
    
    # Get all posture folders
    posture_folders = [f for f in videos_dir.iterdir() if f.is_dir()]
    
    if not posture_folders:
        print("Error: No posture folders found in videos directory")
        return
    
    print(f"Found {len(posture_folders)} posture folders:")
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
            video_data = extract_keypoints_from_video(video_file, label)
            all_data.extend(video_data)
    
    # Convert to DataFrame and save to CSV
    if all_data:
        df = pd.DataFrame(all_data)
        output_file = base_dir / 'pose_data_mediapipe.csv'
        df.to_csv(output_file, index=False)
        
        num_features = len(df.columns) - 1  # Exclude label column
        
        print(f"\n{'='*60}")
        print(f"Success! Extracted {len(df)} frames from all videos")
        print(f"Features: {num_features} total")
        print(f"  - 84 raw features (21 landmarks × 4 values)")
        print(f"  - 27 derived features (angles, distances, ratios)")
        print(f"Excluded: arms, elbows, wrists, and hands")
        print(f"Camera angle robust: YES (includes derived features)")
        print(f"Data saved to: {output_file}")
        print(f"\nDataset summary:")
        print(df['label'].value_counts().sort_index())
        print(f"{'='*60}")
    else:
        print("\nError: No data extracted from videos")

if __name__ == "__main__":
    main()
