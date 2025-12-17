#!/usr/bin/env python3
"""
Test trained posture classification model in real-time using YOLOv8-Pose
Uses webcam to capture video and predict sitting posture
Better accuracy and Pi 5 compatible
"""

import cv2
import pickle
import numpy as np
import time
from pathlib import Path
from ultralytics import YOLO

# YOLOv8-Pose keypoints (COCO format)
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
    """Extract derived features from keypoints"""
    features = {}
    
    nose = keypoints[0]
    left_shoulder = keypoints[5]
    right_shoulder = keypoints[6]
    left_hip = keypoints[11]
    right_hip = keypoints[12]
    left_knee = keypoints[13]
    right_knee = keypoints[14]
    left_ankle = keypoints[15]
    right_ankle = keypoints[16]
    
    shoulder_center = [(left_shoulder[0] + right_shoulder[0]) / 2,
                       (left_shoulder[1] + right_shoulder[1]) / 2]
    hip_center = [(left_hip[0] + right_hip[0]) / 2,
                  (left_hip[1] + right_hip[1]) / 2]
    
    features['back_angle'] = calculate_angle(nose, shoulder_center, hip_center)
    features['left_knee_angle'] = calculate_angle(left_hip, left_knee, left_ankle)
    features['right_knee_angle'] = calculate_angle(right_hip, right_knee, right_ankle)
    features['left_hip_angle'] = calculate_angle(left_shoulder, left_hip, left_knee)
    features['right_hip_angle'] = calculate_angle(right_shoulder, right_hip, right_knee)
    
    torso_length = calculate_distance(shoulder_center, hip_center) + 1e-6
    
    features['nose_to_shoulder_dist'] = calculate_distance(nose, shoulder_center) / torso_length
    features['shoulder_width'] = calculate_distance(left_shoulder, right_shoulder) / torso_length
    features['hip_width'] = calculate_distance(left_hip, right_hip) / torso_length
    
    features['shoulder_y_diff'] = abs(left_shoulder[1] - right_shoulder[1])
    features['shoulder_x_diff'] = abs(left_shoulder[0] - right_shoulder[0])
    features['hip_y_diff'] = abs(left_hip[1] - right_hip[1])
    features['hip_x_diff'] = abs(left_hip[0] - right_hip[0])
    
    features['nose_shoulder_y_diff'] = nose[1] - shoulder_center[1]
    features['shoulder_hip_y_diff'] = shoulder_center[1] - hip_center[1]
    
    features['knee_distance'] = calculate_distance(left_knee, right_knee) / torso_length
    features['ankle_distance'] = calculate_distance(left_ankle, right_ankle) / torso_length
    
    features['knee_ankle_ratio'] = features['knee_distance'] / (features['ankle_distance'] + 1e-6)
    features['shoulder_hip_ratio'] = features['shoulder_width'] / (features['hip_width'] + 1e-6)
    
    return features

def extract_features(keypoints):
    """
    Extract features from YOLOv8 keypoints
    
    Args:
        keypoints: numpy array of shape (17, 2)
        
    Returns:
        numpy array of all features
    """
    features_list = []
    
    # Raw keypoints (only relevant ones)
    for idx in RELEVANT_KEYPOINTS:
        features_list.extend([keypoints[idx, 0], keypoints[idx, 1]])
    
    # Derived features
    derived = extract_derived_features(keypoints)
    features_list.extend(derived.values())
    
    return np.array(features_list)

def draw_relevant_landmarks(frame, keypoints):
    """
    Draw only relevant landmarks and connections (exclude arms)
    
    Args:
        frame: video frame
        keypoints: numpy array of shape (17, 2)
    """
    # Define connections for relevant body parts (no arms)
    RELEVANT_CONNECTIONS = [
        # Face
        (0, 1), (0, 2),  # nose to eyes
        (1, 3), (2, 4),  # eyes to ears
        
        # Torso
        (5, 6),  # shoulders
        (5, 11), (6, 12),  # shoulders to hips
        (11, 12),  # hips
        
        # Left leg
        (11, 13), (13, 15),  # hip to knee to ankle
        
        # Right leg
        (12, 14), (14, 16),  # hip to knee to ankle
    ]
    
    # Draw connections
    for start_idx, end_idx in RELEVANT_CONNECTIONS:
        start_point = tuple(keypoints[start_idx].astype(int))
        end_point = tuple(keypoints[end_idx].astype(int))
        cv2.line(frame, start_point, end_point, (0, 255, 0), 2)
    
    # Draw landmarks
    for idx in RELEVANT_KEYPOINTS:
        point = tuple(keypoints[idx].astype(int))
        cv2.circle(frame, point, 4, (0, 0, 255), -1)
        cv2.circle(frame, point, 5, (255, 255, 255), 1)

def main():
    """Main function to run real-time posture prediction"""
    
    # Define paths
    base_dir = Path(__file__).parent
    model_file = base_dir / 'posture_model_yolo_randomforest.pkl'
    encoder_file = base_dir / 'label_encoder_yolo_randomforest.pkl'
    
    # Check if model files exist
    if not model_file.exists():
        print(f"Error: Model file not found at {model_file}")
        print("Please run train_model.py first to train the model.")
        return
    
    if not encoder_file.exists():
        print(f"Error: Label encoder file not found at {encoder_file}")
        print("Please run train_model.py first to train the model.")
        return
    
    # Load the classifier model and label encoder
    print("Loading classifier model...")
    with open(model_file, 'rb') as f:
        classifier = pickle.load(f)
    
    with open(encoder_file, 'rb') as f:
        label_encoder = pickle.load(f)
    
    print(f"Classifier loaded successfully!")
    print(f"Classes: {list(label_encoder.classes_)}")
    
    # Load YOLOv8-Pose model
    print("\nLoading YOLOv8-Pose model...")
    pose_model = YOLO(base_dir / 'yolov8n-pose.pt')
    print("YOLOv8-Pose loaded successfully!")
    
    # Initialize webcam
    print("\nStarting webcam...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Error: Could not open webcam")
        return
    
    # Set camera resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    print("\nYOLOv8 Posture Detection Started!")
    print("Press 'q' to quit\n")
    
    # Initialize pose model
    pose_model = YOLO(base_dir / 'yolov8n-pose.pt')
    
    # FPS calculation
    fps_start_time = time.time()
    fps_counter = 0
    fps = 0
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        # Calculate FPS
        fps_counter += 1
        if fps_counter >= 10:  # Update FPS every 10 frames
            fps_end_time = time.time()
            fps = fps_counter / (fps_end_time - fps_start_time)
            fps_start_time = fps_end_time
            fps_counter = 0
        
        # No flip - match training data orientation
        # frame = cv2.flip(frame, 1)  # Disabled to match training videos
        
        # Run YOLOv8-Pose inference
        results = pose_model(frame, verbose=False)
        
        # Check if any person detected
        if len(results[0].keypoints) > 0:
            # Get keypoints (17, 2)
            keypoints = results[0].keypoints.xy[0].cpu().numpy()
            
            if keypoints.shape[0] == 17:
                # Draw pose landmarks (only relevant ones)
                draw_relevant_landmarks(frame, keypoints)
                
                # Extract features
                features = extract_features(keypoints)
                
                # Reshape for prediction
                features_reshaped = features.reshape(1, -1)
                
                # Make prediction
                prediction = classifier.predict(features_reshaped)
                prediction_proba = classifier.predict_proba(features_reshaped)
                
                # Get predicted label and confidence
                predicted_label = label_encoder.inverse_transform(prediction)[0]
                confidence = np.max(prediction_proba) * 100
                
                # Display prediction on frame
                text = f"Posture: {predicted_label}"
                confidence_text = f"Confidence: {confidence:.1f}%"
                
                # Display prediction with overlay
                overlay = frame.copy()
                cv2.rectangle(overlay, (10, 10), (700, 150), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
                
                cv2.putText(frame, f"Posture: {predicted_label}", (20, 50),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
                cv2.putText(frame, f"Confidence: {confidence:.1f}%", (20, 95),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
                cv2.putText(frame, f"FPS: {fps:.1f}", (20, 135),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            else:
                cv2.putText(frame, "No pose detected", (20, 50),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
                cv2.putText(frame, f"FPS: {fps:.1f}", (20, 95),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        else:
            # No pose detected
            cv2.putText(frame, "No pose detected", (20, 50), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
            cv2.putText(frame, f"FPS: {fps:.1f}", (20, 95),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        
        # Display instructions
        cv2.putText(frame, "Press 'q' to quit", (20, frame.shape[0] - 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Show the frame
        cv2.imshow('Posture Detection - YOLOv8', frame)
        
        # Break loop on 'q' key press
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    # Release resources
    cap.release()
    cv2.destroyAllWindows()
    print("\nProgram terminated successfully")

if __name__ == "__main__":
    main()
