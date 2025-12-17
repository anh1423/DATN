#!/usr/bin/env python3
"""
OPTIMIZED Real-time MediaPipe Testing - Lightweight
Random Forest only with Temporal Smoothing
Pi 5 ready
"""

import cv2
import mediapipe as mp
import pickle
import numpy as np
import time
from pathlib import Path
from collections import deque

mp_pose = mp.solutions.pose

RELEVANT_LANDMARKS = [
    0, 1, 2, 3, 4, 5, 6, 7, 8,  # Face
    11, 12,  # Shoulders
    23, 24,  # Hips
    25, 26,  # Knees
    27, 28,  # Ankles
    29, 30,  # Heels
    31, 32,  # Feet
]

class KeypointSmoother:
    """Temporal smoothing for stable predictions"""
    def __init__(self, window_size=5):
        self.window_size = window_size
        self.history = deque(maxlen=window_size)
    
    def smooth(self, features):
        self.history.append(features)
        if len(self.history) < 2:
            return features
        return np.mean(self.history, axis=0)

def calculate_angle(p1, p2, p3):
    v1 = np.array([p1.x - p2.x, p1.y - p2.y, p1.z - p2.z])
    v2 = np.array([p3.x - p2.x, p3.y - p2.y, p3.z - p2.z])
    cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-6)
    angle = np.arccos(np.clip(cos_angle, -1.0, 1.0))
    return np.degrees(angle)

def calculate_distance(p1, p2):
    return np.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2 + (p1.z - p2.z)**2)

def extract_derived_features(landmarks):
    features = {}
    
    nose = landmarks[0]
    left_shoulder = landmarks[11]
    right_shoulder = landmarks[12]
    left_hip = landmarks[23]
    right_hip = landmarks[24]
    left_knee = landmarks[25]
    right_knee = landmarks[26]
    left_ankle = landmarks[27]
    right_ankle = landmarks[28]
    
    shoulder_center_x = (left_shoulder.x + right_shoulder.x) / 2
    shoulder_center_y = (left_shoulder.y + right_shoulder.y) / 2
    shoulder_center_z = (left_shoulder.z + right_shoulder.z) / 2
    
    hip_center_x = (left_hip.x + right_hip.x) / 2
    hip_center_y = (left_hip.y + right_hip.y) / 2
    hip_center_z = (left_hip.z + right_hip.z) / 2
    
    class Point:
        def __init__(self, x, y, z):
            self.x, self.y, self.z = x, y, z
    
    shoulder_center = Point(shoulder_center_x, shoulder_center_y, shoulder_center_z)
    hip_center = Point(hip_center_x, hip_center_y, hip_center_z)
    
    features['back_angle'] = calculate_angle(nose, shoulder_center, hip_center)
    features['left_knee_angle'] = calculate_angle(left_hip, left_knee, left_ankle)
    features['right_knee_angle'] = calculate_angle(right_hip, right_knee, right_ankle)
    features['left_hip_angle'] = calculate_angle(left_shoulder, left_hip, left_knee)
    features['right_hip_angle'] = calculate_angle(right_shoulder, right_hip, right_knee)
    
    torso_length = calculate_distance(shoulder_center, hip_center) + 1e-6
    
    features['nose_to_shoulder_dist'] = calculate_distance(nose, shoulder_center) / torso_length
    features['shoulder_width'] = calculate_distance(left_shoulder, right_shoulder) / torso_length
    features['hip_width'] = calculate_distance(left_hip, right_hip) / torso_length
    
    features['shoulder_y_diff'] = abs(left_shoulder.y - right_shoulder.y)
    features['shoulder_x_diff'] = abs(left_shoulder.x - right_shoulder.x)
    features['hip_y_diff'] = abs(left_hip.y - right_hip.y)
    features['hip_x_diff'] = abs(left_hip.x - right_hip.x)
    
    features['nose_shoulder_y_diff'] = nose.y - shoulder_center_y
    features['shoulder_hip_y_diff'] = shoulder_center_y - hip_center_y
    
    features['knee_distance'] = calculate_distance(left_knee, right_knee) / torso_length
    features['ankle_distance'] = calculate_distance(left_ankle, right_ankle) / torso_length
    
    features['nose_z'] = nose.z
    features['shoulder_center_z'] = shoulder_center_z
    features['hip_center_z'] = hip_center_z
    features['left_knee_z'] = left_knee.z
    features['right_knee_z'] = right_knee.z
    
    features['knee_ankle_ratio'] = features['knee_distance'] / (features['ankle_distance'] + 1e-6)
    features['shoulder_hip_ratio'] = features['shoulder_width'] / (features['hip_width'] + 1e-6)
    
    return features

def extract_keypoints(landmarks):
    keypoints = []
    
    for idx in RELEVANT_LANDMARKS:
        landmark = landmarks.landmark[idx]
        keypoints.extend([landmark.x, landmark.y, landmark.z, landmark.visibility])
    
    derived = extract_derived_features(landmarks.landmark)
    keypoints.extend(derived.values())
    
    return np.array(keypoints)

def draw_relevant_landmarks(frame, landmarks):
    h, w, _ = frame.shape
    
    RELEVANT_CONNECTIONS = [
        (0, 1), (0, 2), (1, 3), (2, 4),
        (11, 12), (11, 23), (12, 24), (23, 24),
        (23, 25), (25, 27), (27, 29), (29, 31),
        (24, 26), (26, 28), (28, 30), (30, 32),
    ]
    
    for start_idx, end_idx in RELEVANT_CONNECTIONS:
        start = landmarks.landmark[start_idx]
        end = landmarks.landmark[end_idx]
        
        if start.visibility < 0.5 or end.visibility < 0.5:
            continue
        
        start_point = (int(start.x * w), int(start.y * h))
        end_point = (int(end.x * w), int(end.y * h))
        cv2.line(frame, start_point, end_point, (0, 255, 0), 2)
    
    for idx in RELEVANT_LANDMARKS:
        landmark = landmarks.landmark[idx]
        if landmark.visibility < 0.5:
            continue
        point = (int(landmark.x * w), int(landmark.y * h))
        cv2.circle(frame, point, 4, (0, 0, 255), -1)
        cv2.circle(frame, point, 5, (255, 255, 255), 1)

def main():
    base_dir = Path(__file__).parent
    model_file = base_dir / 'posture_model_mediapipe_randomforest.pkl'
    encoder_file = base_dir / 'label_encoder_mediapipe_randomforest.pkl'
    selector_file = base_dir / 'selector_mediapipe_randomforest.pkl'
    
    if not all([model_file.exists(), encoder_file.exists(), selector_file.exists()]):
        print("Error: Optimized model files not found!")
        print("Run train_model_mediapipe_optimized.py first")
        return
    
    print("Loading optimized models...")
    with open(model_file, 'rb') as f:
        model = pickle.load(f)
    with open(encoder_file, 'rb') as f:
        label_encoder = pickle.load(f)
    with open(selector_file, 'rb') as f:
        selector = pickle.load(f)
    
    print(f"Models loaded! Classes: {list(label_encoder.classes_)}")
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam")
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    print("\nOptimized MediaPipe Detection (Lightweight)")
    print("Model: Random Forest + Temporal Smoothing")
    print("Pi 5 Ready | Press 'q' to quit")
    
    smoother = KeypointSmoother(window_size=5)
    
    # MediaPipe settings (model_complexity=1 for speed)
    with mp_pose.Pose(
        static_image_mode=False,
        model_complexity=1,  # Reduced to 1 for speed
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7,
        smooth_landmarks=True
    ) as pose:
        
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
            if fps_counter >= 10:  # Update every 10 frames
                fps_end_time = time.time()
                fps = fps_counter / (fps_end_time - fps_start_time)
                fps_start_time = fps_end_time
                fps_counter = 0
            
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(image_rgb)
            
            if results.pose_landmarks:
                draw_relevant_landmarks(frame, results.pose_landmarks)
                
                features = extract_keypoints(results.pose_landmarks)
                features_smoothed = smoother.smooth(features)
                features_selected = selector.transform([features_smoothed])
                
                prediction = model.predict(features_selected)
                prediction_proba = model.predict_proba(features_selected)
                
                predicted_label = label_encoder.inverse_transform(prediction)[0]
                confidence = np.max(prediction_proba) * 100
                
                overlay = frame.copy()
                cv2.rectangle(overlay, (10, 10), (650, 180), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
                
                cv2.putText(frame, f"Posture: {predicted_label}", (20, 50),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
                cv2.putText(frame, f"Confidence: {confidence:.1f}%", (20, 95),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
                cv2.putText(frame, "Optimized (Lightweight)", (20, 135),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (128, 128, 128), 1)
                cv2.putText(frame, f"FPS: {fps:.1f}", (20, 170),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            else:
                cv2.putText(frame, "No pose detected", (20, 50),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
                cv2.putText(frame, f"FPS: {fps:.1f}", (20, 95),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            
            cv2.putText(frame, "Press 'q' to quit", (20, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            cv2.imshow('Optimized MediaPipe (Pi 5 Ready)', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    
    cap.release()
    cv2.destroyAllWindows()
    print("\nProgram terminated")

if __name__ == "__main__":
    main()
