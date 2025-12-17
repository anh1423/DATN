#!/usr/bin/env python3
"""
Camera Angle Evaluation Tool
Analyzes different camera angles to recommend the best position for posture classification
"""

import cv2
import mediapipe as mp
import numpy as np
from pathlib import Path
import time

# Initialize MediaPipe Pose
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils

# Key landmarks for posture analysis
KEY_LANDMARKS = {
    'nose': 0,
    'left_shoulder': 11,
    'right_shoulder': 12,
    'left_hip': 23,
    'right_hip': 24,
    'left_knee': 25,
    'right_knee': 26,
}

class CameraAngleAnalyzer:
    def __init__(self):
        self.samples = []
        self.pose = mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
    
    def analyze_frame(self, frame):
        """Analyze a single frame and return metrics"""
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(image_rgb)
        
        if not results.pose_landmarks:
            return None
        
        landmarks = results.pose_landmarks.landmark
        
        # Calculate metrics
        metrics = {
            'visibility': self.calculate_visibility(landmarks),
            'variance': self.calculate_variance(landmarks),
            'asymmetry_sensitivity': self.calculate_asymmetry_sensitivity(landmarks),
            'depth_range': self.calculate_depth_range(landmarks),
            'angle_quality': self.calculate_angle_quality(landmarks),
        }
        
        return metrics, results.pose_landmarks
    
    def calculate_visibility(self, landmarks):
        """Calculate average visibility of key landmarks"""
        visibilities = [landmarks[idx].visibility for idx in KEY_LANDMARKS.values()]
        return np.mean(visibilities)
    
    def calculate_variance(self, landmarks):
        """Calculate variance in landmark positions (higher = better discrimination)"""
        positions = []
        for idx in KEY_LANDMARKS.values():
            positions.append([landmarks[idx].x, landmarks[idx].y, landmarks[idx].z])
        positions = np.array(positions)
        return np.var(positions)
    
    def calculate_asymmetry_sensitivity(self, landmarks):
        """Calculate how well the camera can detect left/right asymmetry"""
        left_shoulder = landmarks[11]
        right_shoulder = landmarks[12]
        left_hip = landmarks[23]
        right_hip = landmarks[24]
        
        # X-axis difference (horizontal separation) - key for side view
        shoulder_x_diff = abs(left_shoulder.x - right_shoulder.x)
        hip_x_diff = abs(left_hip.x - right_hip.x)
        
        # For top-down view, x_diff will be small (bad)
        # For side view, x_diff will be large (good)
        horizontal_separation = (shoulder_x_diff + hip_x_diff) / 2
        
        # Normalize: good side view should have > 0.15
        return min(horizontal_separation / 0.15, 1.0)
    
    def calculate_depth_range(self, landmarks):
        """Calculate range of Z values (depth perception)"""
        z_values = [landmarks[idx].z for idx in KEY_LANDMARKS.values()]
        depth_range = max(z_values) - min(z_values)
        
        # Normalize: good angle should have > 0.3 depth range
        return min(depth_range / 0.3, 1.0)
    
    def calculate_angle_quality(self, landmarks):
        """Calculate quality of angle measurements"""
        # Calculate back angle
        nose = landmarks[0]
        left_shoulder = landmarks[11]
        right_shoulder = landmarks[12]
        left_hip = landmarks[23]
        right_hip = landmarks[24]
        
        shoulder_center_y = (left_shoulder.y + right_shoulder.y) / 2
        hip_center_y = (left_hip.y + right_hip.y) / 2
        
        # Y separation is important for detecting forward/backward lean
        back_separation = abs(nose.y - hip_center_y)
        torso_separation = abs(shoulder_center_y - hip_center_y)
        
        # Good angle should have clear vertical separation
        # Normalize: good angle should have > 0.25
        avg_separation = (back_separation + torso_separation) / 2
        return min(avg_separation / 0.25, 1.0)
    
    def get_overall_score(self, metrics):
        """Calculate overall camera angle quality score (0-100)"""
        if metrics is None:
            return 0
        
        # All metrics are now normalized to 0-1
        # Weighted scoring with stricter requirements
        score = (
            metrics['visibility'] * 0.20 +              # 20% - must see landmarks
            metrics['variance'] * 0.15 +                # 15% - position spread
            metrics['asymmetry_sensitivity'] * 0.30 +   # 30% - CRITICAL for left/right
            metrics['depth_range'] * 0.20 +             # 20% - CRITICAL for 3D
            metrics['angle_quality'] * 0.15             # 15% - angle measurement
        )
        
        # Convert to 0-100 scale
        return score * 100
    
    def draw_metrics(self, frame, metrics, landmarks):
        """Draw metrics and landmarks on frame"""
        h, w, _ = frame.shape
        
        if metrics is None:
            cv2.putText(frame, "No pose detected", (20, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
            return
        
        # Draw landmarks
        for name, idx in KEY_LANDMARKS.items():
            landmark = landmarks.landmark[idx]
            x = int(landmark.x * w)
            y = int(landmark.y * h)
            cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)
        
        # Calculate overall score
        score = self.get_overall_score(metrics)
        
        # Determine quality level
        if score >= 75:
            quality = "EXCELLENT"
            color = (0, 255, 0)  # Green
        elif score >= 60:
            quality = "GOOD"
            color = (0, 255, 255)  # Yellow
        elif score >= 40:
            quality = "FAIR"
            color = (0, 165, 255)  # Orange
        else:
            quality = "POOR"
            color = (0, 0, 255)  # Red
        
        # Draw semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (500, 280), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # Draw metrics
        y_offset = 40
        cv2.putText(frame, f"Camera Angle Quality: {quality}", (20, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        
        y_offset += 35
        cv2.putText(frame, f"Overall Score: {score:.1f}/100", (20, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        y_offset += 30
        cv2.putText(frame, f"Visibility: {metrics['visibility']:.3f}", (20, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        y_offset += 25
        cv2.putText(frame, f"Variance: {metrics['variance']:.4f}", (20, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        y_offset += 25
        asym_color = (0, 255, 0) if metrics['asymmetry_sensitivity'] > 0.7 else (0, 165, 255) if metrics['asymmetry_sensitivity'] > 0.4 else (0, 0, 255)
        cv2.putText(frame, f"Asymmetry: {metrics['asymmetry_sensitivity']:.3f}", (20, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, asym_color, 1)
        
        y_offset += 25
        depth_color = (0, 255, 0) if metrics['depth_range'] > 0.7 else (0, 165, 255) if metrics['depth_range'] > 0.4 else (0, 0, 255)
        cv2.putText(frame, f"Depth: {metrics['depth_range']:.3f}", (20, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, depth_color, 1)
        
        y_offset += 25
        cv2.putText(frame, f"Angle Qual: {metrics['angle_quality']:.3f}", (20, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        # Draw recommendations
        y_offset += 35
        if score < 75:
            cv2.putText(frame, "Recommendations:", (20, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            y_offset += 25
            
            if metrics['visibility'] < 0.7:
                cv2.putText(frame, "- Improve lighting", (30, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                y_offset += 20
            
            if metrics['asymmetry_sensitivity'] < 0.5:
                cv2.putText(frame, "- Move camera to SIDE (critical!)", (30, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                y_offset += 20
            
            if metrics['depth_range'] < 0.5:
                cv2.putText(frame, "- Adjust angle: 30-45deg down", (30, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                y_offset += 20
            
            if metrics['angle_quality'] < 0.5:
                cv2.putText(frame, "- Position behind/beside user", (30, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

def main():
    """Main function to run camera angle evaluation"""
    print("="*60)
    print("Camera Angle Evaluation Tool")
    print("="*60)
    print("\nThis tool helps you find the optimal camera angle for")
    print("posture classification by analyzing:")
    print("  - Landmark visibility")
    print("  - Position variance")
    print("  - Asymmetry detection capability")
    print("  - Depth perception")
    print("  - Angle measurement quality")
    print("\nTry different camera positions and angles!")
    print("Press 'q' to quit, 's' to save current score")
    print("="*60)
    
    analyzer = CameraAngleAnalyzer()
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    if not cap.isOpened():
        print("Error: Could not open webcam")
        return
    
    best_score = 0
    best_metrics = None
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        # Analyze frame
        result = analyzer.analyze_frame(frame)
        
        if result is not None:
            metrics, landmarks = result
            score = analyzer.get_overall_score(metrics)
            
            # Track best score
            if score > best_score:
                best_score = score
                best_metrics = metrics
            
            # Draw metrics
            analyzer.draw_metrics(frame, metrics, landmarks)
        else:
            analyzer.draw_metrics(frame, None, None)
        
        # Show frame
        cv2.imshow('Camera Angle Evaluator', frame)
        
        # Handle key press
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            if result is not None:
                print(f"\n[SAVED] Current Score: {score:.1f}/100")
                print(f"  Visibility: {metrics['visibility']:.3f}")
                print(f"  Asymmetry Sensitivity: {metrics['asymmetry_sensitivity']:.3f}")
                print(f"  Depth Range: {metrics['depth_range']:.3f}")
    
    cap.release()
    cv2.destroyAllWindows()
    
    # Print summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    if best_metrics:
        print(f"Best Score Achieved: {best_score:.1f}/100")
        print(f"\nBest Metrics:")
        print(f"  Visibility: {best_metrics['visibility']:.3f}")
        print(f"  Variance: {best_metrics['variance']:.4f}")
        print(f"  Asymmetry Sensitivity: {best_metrics['asymmetry_sensitivity']:.3f}")
        print(f"  Depth Range: {best_metrics['depth_range']:.3f}")
        print(f"  Angle Quality: {best_metrics['angle_quality']:.3f}")
        
        if best_score >= 75:
            print("\n✅ EXCELLENT camera angle! Good for training.")
        elif best_score >= 60:
            print("\n✓ GOOD camera angle. Should work well.")
        else:
            print("\n⚠ Consider adjusting camera position for better results.")
    
    print("="*60)

if __name__ == "__main__":
    main()
