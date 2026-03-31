import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from utils.ml_utils import generate_medical_data, train_model, generate_shap_explanation
import shap
from database import get_patient_history

def show():
    st.header(f"👨‍⚕️ Clinical Dashboard: {st.session_state['full_name']}")
    
    # Initialization
    df = generate_medical_data()
    model, accuracy, X_background = train_model(df)
    
    # Top Level Search
    target_user = st.text_input("🔍 Search Patient by Username", placeholder="e.g., pat123")
    
    tab1, tab2, tab3 = st.tabs(["New Diagnostic", "AI Reasoning (SHAP)", "Patient Records"])
    
    with tab1:
        st.subheader("Manual Risk Assessment")
        col1, col2 = st.columns(2)
        with col1:
            age = st.slider("Age", 20, 100, 50)
            sex = st.radio("Sex", [1, 0], format_func=lambda x: "Male" if x==1 else "Female")
            cp = st.selectbox("Chest Pain Type", [0, 1, 2, 3])
            trestbps = st.number_input("Resting BP", 90, 200, 120)
        with col2:
            chol = st.number_input("Cholesterol", 100, 600, 200)
            thalach = st.number_input("Max Heart Rate", 60, 220, 150)
            oldpeak = st.number_input("ST Depression", 0.0, 6.0, 1.0)
            ca = st.selectbox("Vessels Colored", [0, 1, 2, 3, 4])
            
        if st.button("Calculate Cardiac Risk", use_container_width=True):
            # Formulate Input
            input_df = pd.DataFrame({
                'Age': [age], 'Sex': [sex], 'ChestPain': [cp], 'RestingBP': [trestbps],
                'Cholesterol': [chol], 'FastingBS': [0], 'RestECG': [1],
                'MaxHR': [thalach], 'ExerciseAngina': [0], 'Oldpeak': [oldpeak],
                'Slope': [1], 'Ca': [ca], 'Thal': [2]
            })
            st.session_state['last_input'] = input_df
            prob = model.predict_proba(input_df)[0][1]
            st.session_state['last_prob'] = prob
            
            if prob > 0.5:
                st.error(f"⚠️ HIGH RISK: {prob*100:.1f}% probability of Heart Disease.")
            else:
                st.success(f"✅ LOW RISK: {prob*100:.1f}% probability.")

    with tab2:
        st.subheader("Black-Box Interpretability")
        if 'last_input' in st.session_state:
            exp_val, shap_vals = generate_shap_explanation(model, st.session_state['last_input'], X_background)
            
            fig, ax = plt.subplots(figsize=(10, 4))
            explanation = shap.Explanation(
                values=shap_vals, base_values=exp_val, 
                data=st.session_state['last_input'].iloc[0].values, 
                feature_names=st.session_state['last_input'].columns.tolist()
            )
            shap.plots.waterfall(explanation, show=False)
            st.pyplot(fig)
            st.info("The red bars indicate features increasing the risk, while blue bars show protective factors.")
        else:
            st.warning("Please run a diagnostic in Tab 1 first.")

    with tab3:
        if target_user:
            history = get_patient_history(target_user)
            if not history.empty:
                st.write(f"Showing history for **{target_user}**")
                st.dataframe(history, use_container_width=True)
            else:
                st.error("No records found for this username.")