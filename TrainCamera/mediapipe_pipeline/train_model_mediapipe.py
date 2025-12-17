#!/usr/bin/env python3
"""
Train posture classification model using MediaPipe extracted keypoints
Loads pose_data_mediapipe.csv and trains a Random Forest classifier
"""

import pandas as pd
import pickle
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import learning_curve

# Set font for Vietnamese support
plt.rcParams['font.family'] = 'DejaVu Sans'

def create_evaluation_plots(model, X_train, X_test, y_train, y_test, label_encoder, output_dir):
    """Create comprehensive evaluation plots"""
    
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    # Get predictions
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)
    
    # Get class names
    class_names = label_encoder.classes_
    
    print("\nCreating evaluation plots...")
    
    # 1. Confusion Matrix
    plt.figure(figsize=(12, 10))
    cm = confusion_matrix(y_test, y_test_pred)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=class_names, yticklabels=class_names)
    plt.title('Confusion Matrix - MediaPipe', fontsize=16, pad=20)
    plt.ylabel('True Label', fontsize=12)
    plt.xlabel('Predicted Label', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.yticks(rotation=0)
    plt.tight_layout()
    plot_path = output_dir / '1_confusion_matrix_mediapipe.png'
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {plot_path}")
    
    # 2. Accuracy Comparison
    train_acc = accuracy_score(y_train, y_train_pred)
    test_acc = accuracy_score(y_test, y_test_pred)
    
    plt.figure(figsize=(8, 6))
    bars = plt.bar(['Training', 'Testing'], [train_acc, test_acc], 
                   color=['#2ecc71', '#3498db'], width=0.6)
    plt.ylim([0, 1.0])
    plt.ylabel('Accuracy', fontsize=12)
    plt.title('Model Accuracy Comparison - MediaPipe', fontsize=14, pad=15)
    
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.3f}',
                ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    plt.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    plot_path = output_dir / '2_accuracy_comparison_mediapipe.png'
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {plot_path}")
    
    # 3. Feature Importance
    feature_importance = model.feature_importances_
    indices = np.argsort(feature_importance)[::-1][:20]  # Top 20
    
    plt.figure(figsize=(10, 8))
    plt.barh(range(len(indices)), feature_importance[indices], color='#e74c3c')
    plt.yticks(range(len(indices)), [f'Feature {i}' for i in indices])
    plt.xlabel('Importance', fontsize=12)
    plt.title('Top 20 Feature Importance - MediaPipe', fontsize=14, pad=15)
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plot_path = output_dir / '3_feature_importance_mediapipe.png'
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {plot_path}")
    
    # 4. Class Distribution
    unique, counts = np.unique(y_train, return_counts=True)
    class_counts = dict(zip(unique, counts))
    
    plt.figure(figsize=(12, 6))
    bars = plt.bar(range(len(class_names)), 
                   [class_counts.get(i, 0) for i in range(len(class_names))],
                   color='#9b59b6')
    plt.xticks(range(len(class_names)), class_names, rotation=45, ha='right')
    plt.ylabel('Number of Samples', fontsize=12)
    plt.title('Training Data Distribution - MediaPipe', fontsize=14, pad=15)
    
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(height)}',
                ha='center', va='bottom', fontsize=10)
    
    plt.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    plot_path = output_dir / '4_class_distribution_mediapipe.png'
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {plot_path}")
    
    # 5. Learning Curve
    train_sizes, train_scores, test_scores = learning_curve(
        model, X_train, y_train, cv=5, n_jobs=-1,
        train_sizes=np.linspace(0.1, 1.0, 10),
        scoring='accuracy'
    )
    
    train_mean = np.mean(train_scores, axis=1)
    train_std = np.std(train_scores, axis=1)
    test_mean = np.mean(test_scores, axis=1)
    test_std = np.std(test_scores, axis=1)
    
    plt.figure(figsize=(10, 6))
    plt.plot(train_sizes, train_mean, 'o-', color='#2ecc71', label='Training score')
    plt.plot(train_sizes, test_mean, 'o-', color='#e74c3c', label='Cross-validation score')
    
    plt.fill_between(train_sizes, train_mean - train_std, train_mean + train_std, 
                     alpha=0.1, color='#2ecc71')
    plt.fill_between(train_sizes, test_mean - test_std, test_mean + test_std,
                     alpha=0.1, color='#e74c3c')
    
    plt.xlabel('Training Set Size', fontsize=12)
    plt.ylabel('Accuracy', fontsize=12)
    plt.title('Learning Curve - MediaPipe', fontsize=14, pad=15)
    plt.legend(loc='best')
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plot_path = output_dir / '5_learning_curve_mediapipe.png'
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {plot_path}")
    
    # 6. Per-class Metrics
    report = classification_report(y_test, y_test_pred, output_dict=True)
    
    metrics = {
        'Precision': [],
        'Recall': [],
        'F1-Score': []
    }
    
    for class_name in class_names:
        if str(label_encoder.transform([class_name])[0]) in report:
            class_report = report[str(label_encoder.transform([class_name])[0])]
            metrics['Precision'].append(class_report['precision'])
            metrics['Recall'].append(class_report['recall'])
            metrics['F1-Score'].append(class_report['f1-score'])
        else:
            metrics['Precision'].append(0)
            metrics['Recall'].append(0)
            metrics['F1-Score'].append(0)
    
    x = np.arange(len(class_names))
    width = 0.25
    
    plt.figure(figsize=(14, 6))
    plt.bar(x - width, metrics['Precision'], width, label='Precision', color='#3498db')
    plt.bar(x, metrics['Recall'], width, label='Recall', color='#2ecc71')
    plt.bar(x + width, metrics['F1-Score'], width, label='F1-Score', color='#e74c3c')
    
    plt.xlabel('Posture Class', fontsize=12)
    plt.ylabel('Score', fontsize=12)
    plt.title('Per-Class Metrics - MediaPipe', fontsize=14, pad=15)
    plt.xticks(x, class_names, rotation=45, ha='right')
    plt.legend()
    plt.ylim([0, 1.0])
    plt.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    plot_path = output_dir / '6_per_class_metrics_mediapipe.png'
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {plot_path}")

def main():
    """Main function to train the model"""
    
    # Define paths
    base_dir = Path(__file__).parent
    data_file = base_dir / 'pose_data_mediapipe.csv'
    model_file = base_dir / 'posture_model_mediapipe.pkl'
    encoder_file = base_dir / 'label_encoder_mediapipe.pkl'
    plots_dir = base_dir / 'evaluation_plots_mediapipe'
    
    # Check if data file exists
    if not data_file.exists():
        print(f"Error: Data file not found at {data_file}")
        print("Please run extract_keypoints_mediapipe.py first to generate the data.")
        return
    
    # Load data
    print(f"Loading data from {data_file}...")
    df = pd.read_csv(data_file)
    
    print(f"Loaded {len(df)} samples")
    print(f"Features: {len(df.columns) - 1}")  # Exclude label column
    print(f"\nClass distribution:")
    print(df['label'].value_counts().sort_index())
    
    # Separate features and labels
    X = df.drop('label', axis=1)
    y = df['label']
    
    # Encode labels
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    
    print(f"\nClasses: {list(label_encoder.classes_)}")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    print(f"\nTraining set: {len(X_train)} samples")
    print(f"Testing set: {len(X_test)} samples")
    
    # Train model
    print("\nTraining Random Forest classifier (MediaPipe)...")
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=None,
        min_samples_split=2,
        min_samples_leaf=1,
        random_state=42,
        n_jobs=-1
    )
    
    model.fit(X_train, y_train)
    print("Training complete!")
    
    # Evaluate
    print("\nEvaluating model...")
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)
    
    train_accuracy = accuracy_score(y_train, y_train_pred)
    test_accuracy = accuracy_score(y_test, y_test_pred)
    
    print(f"\nTraining Accuracy: {train_accuracy:.4f}")
    print(f"Testing Accuracy: {test_accuracy:.4f}")
    
    print("\nClassification Report:")
    print(classification_report(y_test, y_test_pred, 
                                target_names=label_encoder.classes_))
    
    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, y_test_pred))
    
    # Create evaluation plots
    create_evaluation_plots(model, X_train, X_test, y_train, y_test, 
                           label_encoder, plots_dir)
    
    # Save model
    print(f"\nSaving model to {model_file}...")
    with open(model_file, 'wb') as f:
        pickle.dump(model, f)
    
    print(f"Saving label encoder to {encoder_file}...")
    with open(encoder_file, 'wb') as f:
        pickle.dump(label_encoder, f)
    
    print("\n" + "="*60)
    print("Training complete! (MediaPipe)")
    print(f"Model saved to: {model_file}")
    print(f"Label encoder saved to: {encoder_file}")
    print(f"Evaluation plots saved to: {plots_dir}/")
    print("="*60)

if __name__ == "__main__":
    main()
