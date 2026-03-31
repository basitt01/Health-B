import streamlit as st
import numpy as np
import plotly.graph_objects as go
from utils.cv_utils import process_ecg_image
from database import save_patient_record, log_action
import time

def show():
    st.header("⚙️ ECG Processing Terminal")
    
    # Sidebar Configuration
    with st.sidebar:
        st.write("### Upload Configuration")
        target_pat = st.text_input("Patient Username", placeholder="Required")
        strip_time = st.slider("Strip Duration (s)", 5, 30, 10)

    # File Uploader
    uploaded_file = st.file_uploader("Scan ECG Paper", type=['jpg', 'png', 'jpeg'])

    if uploaded_file:
        if not target_pat:
            st.warning("⚠️ Please enter a Patient Username in the sidebar first.")
            return # Stop execution until username is provided

        # Begin Processing
        try:
            with st.status("Analyzing Waveform...", expanded=True) as status:
                st.write("Extracting Hue channels for grid removal...")
                # Reset file pointer to beginning before reading
                uploaded_file.seek(0)
                img_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
                
                # Logic Execution
                results = process_ecg_image(img_bytes)
                
                if results is None:
                    status.update(label="Analysis Failed", state="error")
                    st.error("❌ Invalid Image: The uploaded file does not appear to be a valid ECG scan.")
                    return

                time.sleep(0.5)
                st.write("Applying Savitzky-Golay smoothing filters...")
                time.sleep(0.5)
                st.write("Detecting R-peaks and T-waves...")
                status.update(label="Analysis Complete!", state="complete", expanded=False)

            # Signal Comparison UI
            st.divider()
            c1, c2 = st.columns(2)
            c1.image(results['original'], caption="Raw ECG Scan")
            c2.image(results['processed_mask'], caption="Isolated Signal Mask")

            # Plotly Graph
            st.subheader("Digital Waveform Reconstruction")
            fig = go.Figure()
            
            # Primary Signal
            fig.add_trace(go.Scatter(
                y=results['signal'], 
                name="ECG", 
                line=dict(color='#2E86C1')
            ))
            
            # R-Peak Markers
            fig.add_trace(go.Scatter(
                x=results['r_peaks'], 
                y=results['signal'][results['r_peaks']], 
                mode='markers', 
                name='R-Peak', 
                marker=dict(color='red', size=10, symbol='x')
            ))
            
            st.plotly_chart(fig, use_container_width=True)

            # Metrics
            bpm = int((len(results['r_peaks']) / strip_time) * 60)
            st.metric("Detected Heart Rate", f"{bpm} BPM")

            # --- CRITICAL FIX: INDENTED BUTTON LOGIC ---
            if st.button("Finalize and Save to Cloud", use_container_width=True):
                # 1. Save the health data
                save_patient_record(target_pat, 0, 0, 0.0, bpm)
        
                # 2. Save the Forensic Log (using session state)
                u_name = st.session_state.get('username', 'unknown_user')
                u_role = st.session_state.get('role', 'unknown_role')
                
                log_action(u_name, u_role, "ECG_SAVE", f"BPM: {bpm} for {target_pat}")
                
                st.success(f"✅ Successfully synced {bpm} BPM to {target_pat}!")
                st.balloons()

        except Exception as e:
            st.error(f"An error occurred during processing: {e}")