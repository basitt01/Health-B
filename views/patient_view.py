import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
import time
from database import get_patient_history
from utils.pdf_utils import generate_pdf_report

def show():
    st.header(f"🫀 My Health Portal: {st.session_state['full_name']}")
    
    # 1. Fetch Real Data from SQLite
    df = get_patient_history(st.session_state['username'])
    
    if df.empty:
        st.info("👋 Welcome! Your medical records are currently empty. Once a technician uploads your ECG, your data will appear here.")
        return

    # 2. Key Metrics (Top Row)
    latest = df.iloc[0]
    c1, c2, c3 = st.columns(3)
    
    with c1:
        st.metric("Latest Heart Rate", f"{latest['heart_rate']} BPM")
    with c2:
        status = "Normal" if 60 <= latest['heart_rate'] <= 100 else "Anomalous"
        st.metric("Clinical Status", status)
    with c3:
        # Generate real PDF on the fly
        pdf_path = generate_pdf_report(st.session_state['full_name'], latest['risk_prob'], latest['heart_rate'], status)
        with open(pdf_path, "rb") as f:
            st.download_button("📄 Download Report", f, file_name=f"Report_{st.session_state['username']}.pdf")

    st.markdown("---")

    # 3. Trend Analysis (Middle Row)
    st.subheader("📈 Heart Rate Trends")
    if len(df) > 1:
        # Sorting for chronological order in the graph
        plot_df = df.sort_values('timestamp')
        fig = px.line(plot_df, x='timestamp', y='heart_rate', 
                     title="Heart Rate History", markers=True,
                     labels={"heart_rate": "BPM", "timestamp": "Date of Test"})
        fig.update_traces(line_color='#E74C3C', line_width=3)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("More than one record is needed to generate a trend line.")

    # 4. Live Wearable Simulation (Bottom Row)
    st.markdown("---")
    st.subheader("⌚ Live Monitoring Simulation")
    st.write("Connect to your virtual wearable to see your heart rate in real-time.")
    
    if st.button("Start Live Stream"):
        chart_placeholder = st.empty()
        # Generate 20 points of 'live' data based on the user's average BPM
        base_bpm = latest['heart_rate']
        live_data = []
        
        for i in range(20):
            # Random variation around the base BPM
            new_val = base_bpm + np.random.randint(-3, 4)
            live_data.append(new_val)
            
            # Update Plotly chart
            fig_live = px.line(y=live_data, title="Real-time Pulse Stream")
            fig_live.update_layout(yaxis_range=[40, 160])
            chart_placeholder.plotly_chart(fig_live, use_container_width=True)
            time.sleep(0.5) # Simulate a 0.5s sampling rate
        st.success("Simulation complete. Heart rate is stable.")