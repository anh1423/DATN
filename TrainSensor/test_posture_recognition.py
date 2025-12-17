"""
Test script cho Posture Recognition Model
Kiểm tra model đã train với dữ liệu mẫu
"""

import joblib  # Đổi từ pickle sang joblib
import numpy as np
import pandas as pd

def load_model():
    """Load model và label encoder"""
    try:
        model = joblib.load('9posture_recognition_model.pkl')
        label_encoder = joblib.load('9label_encoder.pkl')
        
        print("✓ Model loaded successfully")
        print(f"✓ Postures: {label_encoder.classes_}")
        return model, label_encoder
    
    except FileNotFoundError:
        print("❌ Model files not found!")
        print("   Please run: python3 posture_recognition.py")
        return None, None

def predict_posture(model, label_encoder, sensor_values):
    """
    Nhận diện tư thế từ 7 giá trị cảm biến
    
    Args:
        model: Random Forest model
        label_encoder: Label encoder
        sensor_values: dict hoặc list với 7 giá trị sensor
    
    Returns:
        dict: {'label': str, 'confidence': float, 'probabilities': dict}
    """
    # Convert input to array
    if isinstance(sensor_values, dict):
        X = np.array([[
            sensor_values['sensor1'],
            sensor_values['sensor2'],
            sensor_values['sensor3'],
            sensor_values['sensor4'],
            sensor_values['sensor5'],
            sensor_values['sensor6'],
            sensor_values['sensor7']
        ]])
    else:
        X = np.array([sensor_values])
    
    # Predict
    prediction = model.predict(X)
    probabilities = model.predict_proba(X)[0]
    
    # Get label
    label = label_encoder.inverse_transform(prediction)[0]
    confidence = probabilities.max()
    
    # Get all probabilities
    prob_dict = {}
    for i, class_label in enumerate(label_encoder.classes_):
        prob_dict[class_label] = probabilities[i]
    
    return {
        'label': label,
        'confidence': confidence,
        'probabilities': prob_dict
    }

def test_with_sample_data():
    """Test với dữ liệu mẫu"""
    
    # Load model
    model, label_encoder = load_model()
    if model is None:
        return
    
    print("\n" + "="*60)
    print("TESTING POSTURE RECOGNITION MODEL")
    print("="*60)
    
    # Test cases - Dữ liệu mẫu cho mỗi tư thế
    test_cases = [
        {
            'name': 'Sitting Upright (Ngồi đúng)',
            'sensors': {
                'sensor1': 2500.0,
                'sensor2': 2500.0,
                'sensor3': 2500.0,
                'sensor4': 2500.0,
                'sensor5': 2500.0,
                'sensor6': 2500.0,
                'sensor7': 2500.0
            },
            'expected': 'Sitting_upright'
        },
        {
            'name': 'Upper Body Hunched (Gù lưng)',
            'sensors': {
                'sensor1': 4095.0,
                'sensor2': 4095.0,
                'sensor3': 100.0,
                'sensor4': 100.0,
                'sensor5': 2500.0,
                'sensor6': 2500.0,
                'sensor7': 2500.0
            },
            'expected': 'Upper_body_hunched'
        },
        {
            'name': 'Leaning Left (Nghiêng trái)',
            'sensors': {
                'sensor1': 4095.0,
                'sensor2': 100.0,
                'sensor3': 4095.0,
                'sensor4': 100.0,
                'sensor5': 2500.0,
                'sensor6': 2500.0,
                'sensor7': 2500.0
            },
            'expected': 'Leaning_left'
        },
        {
            'name': 'Leaning Right (Nghiêng phải)',
            'sensors': {
                'sensor1': 100.0,
                'sensor2': 4095.0,
                'sensor3': 100.0,
                'sensor4': 4095.0,
                'sensor5': 2500.0,
                'sensor6': 2500.0,
                'sensor7': 2500.0
            },
            'expected': 'Leaning_right'
        },
        {
            'name': 'ESP32 Sample Data (Dữ liệu từ ESP32)',
            'sensors': {
                'sensor1': 4095.0,
                'sensor2': 4095.0,
                'sensor3': 4095.0,
                'sensor4': 4095.0,
                'sensor5': 4095.0,
                'sensor6': 3.1,
                'sensor7': 9.15
            },
            'expected': None  # Không biết trước
        }
    ]
    
    # Run tests
    for i, test in enumerate(test_cases, 1):
        print(f"\n{'='*60}")
        print(f"TEST {i}: {test['name']}")
        print(f"{'='*60}")
        
        # Print sensor values
        print("\nSensor values:")
        for key, value in test['sensors'].items():
            print(f"  {key}: {value:8.2f}")
        
        # Predict
        result = predict_posture(model, label_encoder, test['sensors'])
        
        # Print result
        print(f"\n🎯 Predicted Posture: {result['label']}")
        print(f"📊 Confidence: {result['confidence']*100:.2f}%")
        
        # Print top 3 probabilities
        print("\nTop 3 probabilities:")
        sorted_probs = sorted(result['probabilities'].items(), 
                            key=lambda x: x[1], reverse=True)
        for j, (posture, prob) in enumerate(sorted_probs[:3], 1):
            print(f"  {j}. {posture:25s} {prob*100:6.2f}%")
        
        # Check if correct
        if test['expected']:
            if result['label'] == test['expected']:
                print(f"\n✅ CORRECT! (Expected: {test['expected']})")
            else:
                print(f"\n❌ WRONG! (Expected: {test['expected']}, Got: {result['label']})")
    
    print("\n" + "="*60)
    print("TESTING COMPLETE")
    print("="*60)

def interactive_test():
    """Test tương tác - nhập giá trị sensor thủ công"""
    
    # Load model
    model, label_encoder = load_model()
    if model is None:
        return
    
    print("\n" + "="*60)
    print("INTERACTIVE POSTURE RECOGNITION TEST")
    print("="*60)
    print("\nEnter sensor values (0-4095) or press Enter to use default")
    
    sensor_values = {}
    defaults = [2500, 2500, 2500, 2500, 2500, 2500, 2500]
    
    for i in range(1, 8):
        while True:
            try:
                value = input(f"Sensor {i} [{defaults[i-1]}]: ").strip()
                if value == "":
                    sensor_values[f'sensor{i}'] = defaults[i-1]
                else:
                    sensor_values[f'sensor{i}'] = float(value)
                break
            except ValueError:
                print("  Invalid input! Please enter a number.")
    
    # Predict
    result = predict_posture(model, label_encoder, sensor_values)
    
    # Print result
    print("\n" + "="*60)
    print("PREDICTION RESULT")
    print("="*60)
    print(f"\n🎯 Posture: {result['label']}")
    print(f"📊 Confidence: {result['confidence']*100:.2f}%")
    
    print("\nAll probabilities:")
    for posture, prob in sorted(result['probabilities'].items(), 
                               key=lambda x: x[1], reverse=True):
        bar = "█" * int(prob * 50)
        print(f"  {posture:25s} {prob*100:6.2f}% {bar}")

if __name__ == "__main__":
    import sys
    
    print("="*60)
    print("POSTURE RECOGNITION MODEL - TEST SCRIPT")
    print("="*60)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        interactive_test()
    else:
        test_with_sample_data()
        
        print("\n💡 Tip: Run with --interactive flag for manual testing:")
        print("   python3 test_posture_recognition.py --interactive")
