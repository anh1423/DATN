#!/usr/bin/env python3
"""
OPTIMIZED MediaPipe Training - Random Forest Only
Lightweight version for Pi 5 deployment
Includes: Feature Selection + Hyperparameter Tuning
"""

import pandas as pd
import pickle
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.family'] = 'DejaVu Sans'

def create_evaluation_plots(model, X_train, X_test, y_train, y_test, label_encoder, output_dir):
    """Create evaluation plots"""
    
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)
    class_names = label_encoder.classes_
    
    print("\nCreating evaluation plots...")
    
    # Confusion Matrix
    plt.figure(figsize=(12, 10))
    cm = confusion_matrix(y_test, y_test_pred)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=class_names, yticklabels=class_names)
    plt.title('Confusion Matrix - Optimized MediaPipe', fontsize=16, pad=20)
    plt.ylabel('True Label', fontsize=12)
    plt.xlabel('Predicted Label', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(output_dir / 'confusion_matrix_mediapipe_randomforest.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: confusion_matrix_mediapipe_randomforest.png")
    
    # Accuracy Comparison
    train_acc = accuracy_score(y_train, y_train_pred)
    test_acc = accuracy_score(y_test, y_test_pred)
    
    plt.figure(figsize=(8, 6))
    bars = plt.bar(['Training', 'Testing'], [train_acc, test_acc], 
                   color=['#2ecc71', '#3498db'], width=0.6)
    plt.ylim([0, 1.0])
    plt.ylabel('Accuracy', fontsize=12)
    plt.title('Model Accuracy - Optimized', fontsize=14, pad=15)
    
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.3f}', ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    plt.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_dir / 'accuracy_mediapipe_randomforest.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: accuracy_mediapipe_randomforest.png")

def main():
    """Main training function"""
    
    base_dir = Path(__file__).parent
    data_file = base_dir / 'pose_data_mediapipe.csv'
    
    if not data_file.exists():
        print(f"Error: {data_file} not found")
        print("Run extract_keypoints_mediapipe.py first")
        return
    
    print("="*70)
    print("OPTIMIZED MEDIAPIPE TRAINING - RANDOM FOREST ONLY")
    print("Lightweight for Pi 5 Deployment")
    print("="*70)
    
    # Load data
    print(f"\n[1/4] Loading data...")
    df = pd.read_csv(data_file)
    print(f"  {len(df)} samples, {len(df.columns)-1} features")
    
    X = df.drop('label', axis=1)
    y = df['label']
    
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    
    print(f"  Classes: {list(label_encoder.classes_)}")
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    print(f"  Train: {len(X_train)} | Test: {len(X_test)}")
    
    # Feature Selection
    print("\n[2/4] Feature selection...")
    k_best = min(70, X_train.shape[1])
    selector = SelectKBest(f_classif, k=k_best)
    X_train_selected = selector.fit_transform(X_train, y_train)
    X_test_selected = selector.transform(X_test)
    print(f"  Selected {k_best} best features")
    
    # Hyperparameter Tuning
    print("\n[3/4] Hyperparameter tuning...")
    print("  This may take a few minutes...")
    
    param_grid = {
        'n_estimators': [100, 200, 300],
        'max_depth': [None, 20, 30],
        'min_samples_split': [2, 5],
        'min_samples_leaf': [1, 2],
        'max_features': ['sqrt', 'log2']
    }
    
    rf_base = RandomForestClassifier(random_state=42, n_jobs=-1)
    grid_search = GridSearchCV(
        rf_base, param_grid, cv=5, scoring='accuracy',
        n_jobs=-1, verbose=1
    )
    
    grid_search.fit(X_train_selected, y_train)
    
    print(f"\n  Best params: {grid_search.best_params_}")
    print(f"  Best CV score: {grid_search.best_score_:.4f}")
    
    best_model = grid_search.best_estimator_
    
    # Evaluation
    print("\n[4/4] Evaluating...")
    
    train_acc = best_model.score(X_train_selected, y_train)
    test_acc = best_model.score(X_test_selected, y_test)
    
    print(f"\n  Training Accuracy: {train_acc:.4f}")
    print(f"  Testing Accuracy: {test_acc:.4f}")
    
    y_test_pred = best_model.predict(X_test_selected)
    print(f"\n  Classification Report:")
    print(classification_report(y_test, y_test_pred, 
                                target_names=label_encoder.classes_))
    
    # Create plots
    plots_dir = base_dir / 'evaluation_plots_mediapipe_randomforest'
    create_evaluation_plots(best_model, X_train_selected, X_test_selected,
                           y_train, y_test, label_encoder, plots_dir)
    
    # Save models
    print("\n[SAVING] Models...")
    
    model_file = base_dir / 'posture_model_mediapipe_randomforest.pkl'
    with open(model_file, 'wb') as f:
        pickle.dump(best_model, f)
    print(f"  Model: {model_file}")
    
    encoder_file = base_dir / 'label_encoder_mediapipe_randomforest.pkl'
    with open(encoder_file, 'wb') as f:
        pickle.dump(label_encoder, f)
    print(f"  Encoder: {encoder_file}")
    
    selector_file = base_dir / 'selector_mediapipe_randomforest.pkl'
    with open(selector_file, 'wb') as f:
        pickle.dump(selector, f)
    print(f"  Selector: {selector_file}")
    
    print("\n" + "="*70)
    print("TRAINING COMPLETE!")
    print("="*70)
    print(f"Model: Random Forest (Optimized)")
    print(f"Test Accuracy: {test_acc:.4f}")
    print(f"Lightweight: YES (Pi 5 ready)")
    print("="*70)

if __name__ == "__main__":
    main()
