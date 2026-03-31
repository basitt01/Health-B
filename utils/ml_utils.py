import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import shap
import streamlit as st

@st.cache_data
def generate_medical_data(n_samples=500):
    """
    Generates a synthetic medical dataset mimicking the UCI Cleveland Heart Disease structure.
    High-level note: This uses a weighted risk-score to ensure the ML model learns 
    realistic clinical patterns (e.g., age and cholesterol affecting the target).
    """
    np.random.seed(42)
    age = np.random.randint(29, 78, n_samples)
    sex = np.random.randint(0, 2, n_samples)
    cp = np.random.randint(0, 4, n_samples) # Chest pain type
    trestbps = np.random.normal(130, 15, n_samples).astype(int)
    chol = np.random.normal(240, 40, n_samples).astype(int)
    fbs = np.random.choice([0, 1], p=[0.85, 0.15], size=n_samples)
    restecg = np.random.randint(0, 3, n_samples)
    thalach = np.random.normal(150, 20, n_samples).astype(int)
    exang = np.random.randint(0, 2, n_samples)
    oldpeak = np.random.exponential(1, n_samples).round(1)
    slope = np.random.randint(0, 3, n_samples)
    ca = np.random.randint(0, 4, n_samples)
    thal = np.random.randint(0, 4, n_samples)
    
    # Target variable generation based on logical clinical risk factors
    risk_score = (age/78)*0.2 + (trestbps/200)*0.2 + (chol/600)*0.2 + (exang)*0.2 + (cp/3)*0.2
    target = (risk_score > 0.45).astype(int)
    
    df = pd.DataFrame({
        'Age': age, 'Sex': sex, 'ChestPain': cp, 'RestingBP': trestbps,
        'Cholesterol': chol, 'FastingBS': fbs, 'RestECG': restecg,
        'MaxHR': thalach, 'ExerciseAngina': exang, 'Oldpeak': oldpeak,
        'Slope': slope, 'Ca': ca, 'Thal': thal, 'Target': target
    })
    return df

@st.cache_resource
def train_model(df):
    """Trains a Random Forest Classifier and returns the model and accuracy."""
    X = df.drop('Target', axis=1)
    y = df['Target']
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Using a Random Forest for non-linear clinical feature relationships
    clf = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=5)
    clf.fit(X_train, y_train)
    
    y_pred = clf.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    return clf, accuracy, X

def generate_shap_explanation(model, input_data, X_background):
    """
    Generates SHAP values for model interpretability.
    Handles multi-class output by slicing for the 'Heart Disease' (Class 1) outcome.
    """
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(input_data)
    
    # Extracting the Base Value (expected output)
    base_val = explainer.expected_value
    if isinstance(base_val, (list, np.ndarray)) and len(base_val) > 1:
        base_val = base_val[1] # Focus on Class 1 (Risk)

    # Extracting the SHAP contribution values for the waterfall plot
    if isinstance(shap_values, list):
        # Format: [class0_values, class1_values]
        actual_vals = shap_values[1][0] 
    elif len(shap_values.shape) == 3:
        # Format: (samples, features, classes)
        actual_vals = shap_values[0, :, 1]
    else:
        actual_vals = shap_values[0]

    return base_val, actual_vals