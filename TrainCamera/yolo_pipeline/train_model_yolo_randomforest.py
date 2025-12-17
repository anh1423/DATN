#!/usr/bin/env python3
"""
Train Random Forest classifier for posture classification
Loads pose_data.csv and trains a model to classify sitting postures
Includes comprehensive visualization and evaluation
"""

import pandas as pd
import pickle
from pathlib import Path
from sklearn.model_selection import train_test_split, learning_curve
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# Set Vietnamese font support
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

def plot_confusion_matrix(cm, class_names, save_path):
    """Plot confusion matrix heatmap"""
    plt.figure(figsize=(12, 10))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=class_names, yticklabels=class_names,
                cbar_kws={'label': 'So luong'})
    plt.title('Ma tran nham lan (Confusion Matrix)', fontsize=16, fontweight='bold', pad=20)
    plt.ylabel('Nhan that', fontsize=12)
    plt.xlabel('Nhan du doan', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")

def plot_accuracy_comparison(train_acc, test_acc, save_path):
    """Plot train vs test accuracy comparison"""
    plt.figure(figsize=(8, 6))
    accuracies = [train_acc * 100, test_acc * 100]
    labels = ['Train', 'Test']
    colors = ['#2ecc71', '#3498db']
    
    bars = plt.bar(labels, accuracies, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels on bars
    for bar, acc in zip(bars, accuracies):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{acc:.2f}%',
                ha='center', va='bottom', fontsize=14, fontweight='bold')
    
    plt.title('So sanh do chinh xac', fontsize=16, fontweight='bold', pad=20)
    plt.ylabel('Do chinh xac (%)', fontsize=12)
    plt.ylim(0, 105)
    plt.grid(axis='y', alpha=0.3, linestyle='--')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")

def plot_feature_importance(feature_importance, feature_names, save_path, top_n=8):
    """Plot top N feature importance"""
    # Get top N features
    top_indices = np.argsort(feature_importance)[-top_n:]
    top_features = [feature_names[i] for i in top_indices]
    top_importance = feature_importance[top_indices]
    
    plt.figure(figsize=(10, 6))
    colors = plt.cm.viridis(np.linspace(0.3, 0.9, top_n))
    bars = plt.barh(range(top_n), top_importance, color=colors, edgecolor='black', linewidth=1)
    
    # Add value labels
    for i, (bar, val) in enumerate(zip(bars, top_importance)):
        plt.text(val, i, f' {val:.3f}', va='center', fontsize=10, fontweight='bold')
    
    plt.yticks(range(top_n), top_features)
    plt.xlabel('Tam quan trong', fontsize=12)
    plt.title(f'Tam quan trong cua cac dc cam bien (Top {top_n})', fontsize=16, fontweight='bold', pad=20)
    plt.grid(axis='x', alpha=0.3, linestyle='--')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")

def plot_class_distribution(y, class_names, save_path):
    """Plot class distribution"""
    unique, counts = np.unique(y, return_counts=True)
    class_labels = [class_names[i] for i in unique]
    
    plt.figure(figsize=(12, 6))
    colors = plt.cm.tab10(np.linspace(0, 1, len(unique)))
    bars = plt.bar(range(len(unique)), counts, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels on bars
    for bar, count in zip(bars, counts):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{count}',
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    plt.xticks(range(len(unique)), class_labels, rotation=45, ha='right')
    plt.ylabel('So mau', fontsize=12)
    plt.title('Phan bo du lieu theo tu the', fontsize=16, fontweight='bold', pad=20)
    plt.grid(axis='y', alpha=0.3, linestyle='--')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")

def plot_learning_curve(estimator, X, y, save_path):
    """Plot learning curve"""
    train_sizes, train_scores, test_scores = learning_curve(
        estimator, X, y, cv=5, n_jobs=-1, 
        train_sizes=np.linspace(0.1, 1.0, 10),
        scoring='accuracy'
    )
    
    train_mean = np.mean(train_scores, axis=1) * 100
    train_std = np.std(train_scores, axis=1) * 100
    test_mean = np.mean(test_scores, axis=1) * 100
    test_std = np.std(test_scores, axis=1) * 100
    
    plt.figure(figsize=(10, 6))
    plt.plot(train_sizes, train_mean, 'o-', color='#2ecc71', label='Train', linewidth=2, markersize=8)
    plt.plot(train_sizes, test_mean, 'o-', color='#3498db', label='Test', linewidth=2, markersize=8)
    
    plt.fill_between(train_sizes, train_mean - train_std, train_mean + train_std, alpha=0.15, color='#2ecc71')
    plt.fill_between(train_sizes, test_mean - test_std, test_mean + test_std, alpha=0.15, color='#3498db')
    
    plt.xlabel('Ty le du lieu train', fontsize=12)
    plt.ylabel('Do chinh xac (%)', fontsize=12)
    plt.title('Duong cong hoc (Learning Curve)', fontsize=16, fontweight='bold', pad=20)
    plt.legend(loc='lower right', fontsize=11)
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")

def plot_per_class_metrics(report_dict, class_names, save_path):
    """Plot precision, recall, f1-score per class"""
    metrics = ['precision', 'recall', 'f1-score']
    n_classes = len(class_names)
    
    # Extract metrics for each class
    precision = [report_dict[cls]['precision'] for cls in class_names]
    recall = [report_dict[cls]['recall'] for cls in class_names]
    f1 = [report_dict[cls]['f1-score'] for cls in class_names]
    
    x = np.arange(n_classes)
    width = 0.25
    
    plt.figure(figsize=(14, 6))
    plt.bar(x - width, precision, width, label='Precision', color='#e74c3c', alpha=0.8, edgecolor='black')
    plt.bar(x, recall, width, label='Recall', color='#3498db', alpha=0.8, edgecolor='black')
    plt.bar(x + width, f1, width, label='F1-Score', color='#2ecc71', alpha=0.8, edgecolor='black')
    
    plt.xlabel('Tu the', fontsize=12)
    plt.ylabel('Gia tri', fontsize=12)
    plt.title('Precision, Recall, F1-Score theo tu the', fontsize=16, fontweight='bold', pad=20)
    plt.xticks(x, class_names, rotation=45, ha='right')
    plt.legend(loc='lower right', fontsize=11)
    plt.ylim(0, 1.1)
    plt.grid(axis='y', alpha=0.3, linestyle='--')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")

def main():
    """Main function to train the Random Forest model"""
    
    # Define paths
    base_dir = Path(__file__).parent
    data_file = base_dir / 'pose_data_yolo.csv'
    model_file = base_dir / 'posture_model_yolo_randomforest.pkl'
    encoder_file = base_dir / 'label_encoder_yolo_randomforest.pkl'
    plots_dir = base_dir / 'evaluation_plots_yolo_randomforest'
    
    # Create plots directory
    plots_dir.mkdir(exist_ok=True)
    
    # Check if data file exists
    if not data_file.exists():
        print(f"Error: Data file not found at {data_file}")
        print("Please run extract_keypoints.py first to generate the data.")
        return
    
    print("Loading data...")
    df = pd.read_csv(data_file)
    
    print(f"Dataset shape: {df.shape}")
    print(f"\nClass distribution:")
    print(df['label'].value_counts().sort_index())
    
    # Separate features and labels
    X = df.drop('label', axis=1)
    y = df['label']
    
    # Encode labels
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    
    print(f"\nClasses: {list(label_encoder.classes_)}")
    
    # Split data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    print(f"\nTraining set size: {len(X_train)}")
    print(f"Testing set size: {len(X_test)}")
    
    # Train Random Forest classifier
    print("\nTraining Random Forest classifier...")
    rf_classifier = RandomForestClassifier(
        n_estimators=100,
        max_depth=20,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
        verbose=1
    )
    
    rf_classifier.fit(X_train, y_train)
    
    # Make predictions
    print("\nEvaluating model...")
    y_pred_train = rf_classifier.predict(X_train)
    y_pred_test = rf_classifier.predict(X_test)
    
    # Calculate accuracies
    train_accuracy = accuracy_score(y_train, y_pred_train)
    test_accuracy = accuracy_score(y_test, y_pred_test)
    
    print(f"\n{'='*60}")
    print(f"Training Accuracy: {train_accuracy:.4f} ({train_accuracy*100:.2f}%)")
    print(f"Testing Accuracy: {test_accuracy:.4f} ({test_accuracy*100:.2f}%)")
    print(f"{'='*60}")
    
    # Classification report
    print("\nClassification Report:")
    report_str = classification_report(
        y_test, 
        y_pred_test, 
        target_names=label_encoder.classes_,
        digits=4
    )
    print(report_str)
    
    # Get report as dict for plotting
    report_dict = classification_report(
        y_test, 
        y_pred_test, 
        target_names=label_encoder.classes_,
        output_dict=True
    )
    
    # Confusion matrix
    print("\nConfusion Matrix:")
    cm = confusion_matrix(y_test, y_pred_test)
    print(cm)
    
    # Feature importance
    feature_importance = rf_classifier.feature_importances_
    top_features_idx = np.argsort(feature_importance)[-10:][::-1]
    
    print("\nTop 10 Most Important Features:")
    for idx in top_features_idx:
        print(f"  {X.columns[idx]}: {feature_importance[idx]:.4f}")
    
    # Generate visualizations
    print("\nGenerating evaluation plots...")
    
    # 1. Confusion Matrix
    plot_confusion_matrix(cm, label_encoder.classes_, 
                         plots_dir / '1_confusion_matrix_yolo_randomforest.png')
    
    # 2. Accuracy Comparison
    plot_accuracy_comparison(train_accuracy, test_accuracy,
                            plots_dir / '2_accuracy_comparison_yolo_randomforest.png')
    
    # 3. Feature Importance
    plot_feature_importance(feature_importance, X.columns,
                           plots_dir / '3_feature_importance_yolo_randomforest.png')
    
    # 4. Class Distribution
    plot_class_distribution(y_encoded, label_encoder.classes_,
                           plots_dir / '4_class_distribution_yolo_randomforest.png')
    
    # 5. Learning Curve
    print("  Generating learning curve (this may take a while)...")
    plot_learning_curve(rf_classifier, X, y_encoded,
                       plots_dir / '5_learning_curve_yolo_randomforest.png')
    
    # 6. Per-class Metrics
    plot_per_class_metrics(report_dict, label_encoder.classes_,
                          plots_dir / '6_per_class_metrics_yolo_randomforest.png')
    
    # Save the model and label encoder
    print(f"\nSaving model to {model_file}...")
    with open(model_file, 'wb') as f:
        pickle.dump(rf_classifier, f)
    
    print(f"Saving label encoder to {encoder_file}...")
    with open(encoder_file, 'wb') as f:
        pickle.dump(label_encoder, f)
    
    print(f"\n{'='*60}")
    print("Training complete!")
    print(f"Model saved to: {model_file}")
    print(f"Label encoder saved to: {encoder_file}")
    print(f"Evaluation plots saved to: {plots_dir}/")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
