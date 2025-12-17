#!/usr/bin/env python3
"""
Test trained posture classification model in real-time
Uses webcam to capture video and predict sitting posture
Only uses relevant landmarks (excludes arms and hands)
Includes derived features for camera angle robustness
"""

import cv2
import mediapipe as mp
import pickle
import numpy as np
from pathlib import Path

# Initialize MediaPipe Pose
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils

# Define the same relevant landmarks used in training
# Must match RELEVANT_LANDMARKS in extract_keypoints.py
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
    Must match extract_keypoints.py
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

def extract_keypoints(landmarks):
    """
    Extract keypoints from MediaPipe pose landmarks
    Includes both raw landmarks and derived features
    
    Args:
        landmarks: MediaPipe pose landmarks
        
    Returns:
        numpy array of all features (raw + derived)
    """
    features = []
    
    # Extract raw landmarks
    for idx in RELEVANT_LANDMARKS:
        landmark = landmarks.landmark[idx]
        features.extend([landmark.x, landmark.y, landmark.z, landmark.visibility])
    
    # Extract derived features
    derived = extract_derived_features(landmarks.landmark)
    features.extend(derived.values())
    
    return np.array(features)

def draw_relevant_landmarks(frame, landmarks):
    """
    Draw only relevant landmarks and connections (exclude arms)
    """
    h, w, _ = frame.shape
    
    # Define connections for relevant body parts only (no arms)
    RELEVANT_CONNECTIONS = [
        # Face
        (0, 1), (1, 2), (2, 3),  # Left eye
        (0, 4), (4, 5), (5, 6),  # Right eye
        (2, 7), (5, 8),          # Eyes to ears
        
        # Torso
        (11, 12),  # Shoulders
        (11, 23), (12, 24),  # Shoulders to hips
        (23, 24),  # Hips
        
        # Left leg
        (23, 25), (25, 27),  # Hip to knee to ankle
        (27, 29), (29, 31),  # Ankle to heel to toe
        
        # Right leg
        (24, 26), (26, 28),  # Hip to knee to ankle
        (28, 30), (30, 32),  # Ankle to heel to toe
    ]
    
    # Draw connections
    for connection in RELEVANT_CONNECTIONS:
        start_idx, end_idx = connection
        
        start_landmark = landmarks.landmark[start_idx]
        end_landmark = landmarks.landmark[end_idx]
        
        # Check visibility
        if start_landmark.visibility < 0.5 or end_landmark.visibility < 0.5:
            continue
        
        # Convert to pixel coordinates
        start_x = int(start_landmark.x * w)
        start_y = int(start_landmark.y * h)
        end_x = int(end_landmark.x * w)
        end_y = int(end_landmark.y * h)
        
        # Draw connection line
        cv2.line(frame, (start_x, start_y), (end_x, end_y), (0, 255, 0), 2)
    
    # Draw landmarks
    for idx in RELEVANT_LANDMARKS:
        landmark = landmarks.landmark[idx]
        
        if landmark.visibility < 0.5:
            continue
        
        x = int(landmark.x * w)
        y = int(landmark.y * h)
        
        # Draw circle for landmark
        cv2.circle(frame, (x, y), 4, (0, 0, 255), -1)
        cv2.circle(frame, (x, y), 5, (255, 255, 255), 1)

def main():
    """Main function to run real-time posture prediction"""
    
    # Define paths
    base_dir = Path(__file__).parent
    model_file = base_dir / 'posture_model_mediapipe.pkl'
    encoder_file = base_dir / 'label_encoder_mediapipe.pkl'
    
    # Check if model files exist
    if not model_file.exists():
        print(f"Error: Model file not found at {model_file}")
        print("Please run train_model.py first to train the model.")
        return
    
    if not encoder_file.exists():
        print(f"Error: Label encoder file not found at {encoder_file}")
        print("Please run train_model.py first to train the model.")
        return
    
    # Load the model and label encoder
    print("Loading model...")
    with open(model_file, 'rb') as f:
        model = pickle.load(f)
    
    with open(encoder_file, 'rb') as f:
        label_encoder = pickle.load(f)
    
    print(f"Model loaded successfully!")
    print(f"Classes: {list(label_encoder.classes_)}")
    
    # Initialize webcam
    print("\nStarting webcam...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Error: Could not open webcam")
        return
    
    # Set camera resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    print("\nReal-time posture detection started!")
    print("Press 'q' to quit")
    
    with mp_pose.Pose(
        static_image_mode=False,
        model_complexity=1,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    ) as pose:
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                print("Error: Failed to capture frame")
                break
            
            # No flip - match training data orientation
            # frame = cv2.flip(frame, 1)  # Disabled to match training videos
            
            # Convert BGR to RGB
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Process the frame
            results = pose.process(image_rgb)
            
            # Draw pose landmarks (only relevant ones, no arms)
            if results.pose_landmarks:
                # Custom drawing - only relevant landmarks
                draw_relevant_landmarks(frame, results.pose_landmarks)
                
                # Extract keypoints
                keypoints = extract_keypoints(results.pose_landmarks)
                
                # Reshape for prediction
                keypoints_reshaped = keypoints.reshape(1, -1)
                
                # Make prediction
                prediction = model.predict(keypoints_reshaped)
                prediction_proba = model.predict_proba(keypoints_reshaped)
                
                # Get predicted label and confidence
                predicted_label = label_encoder.inverse_transform(prediction)[0]
                confidence = np.max(prediction_proba) * 100
                
                # Display prediction on frame
                text = f"Posture: {predicted_label}"
                confidence_text = f"Confidence: {confidence:.1f}%"
                
                # Add semi-transparent background for text
                overlay = frame.copy()
                cv2.rectangle(overlay, (10, 10), (600, 120), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
                
                # Draw text
                cv2.putText(frame, text, (20, 50), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
                cv2.putText(frame, confidence_text, (20, 95), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
            else:
                # No pose detected
                cv2.putText(frame, "No pose detected", (20, 50), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
            
            # Display FPS
            cv2.putText(frame, "Press 'q' to quit", (20, frame.shape[0] - 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Show the frame
            cv2.imshow('Posture Detection', frame)
            
            # Break loop on 'q' key press
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    
    # Release resources
    cap.release()
    cv2.destroyAllWindows()
    print("\nProgram terminated successfully")

if __name__ == "__main__":
    main()
