import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from database import get_audit_logs

def show():
    # --- Custom CSS for a "Dark Security" feel ---
    st.markdown("""
        <style>
        /* Modern Metric Card Container */
        .metric-card { 
            background-color: #1e2130; 
            padding: 15px; 
            border-radius: 12px; 
            border: 1px solid rgba(0, 212, 255, 0.2);
            border-left: 5px solid #00d4ff;
            margin-bottom: 10px;
        }
        /* Customizing the standard Streamlit metric font */
        [data-testid="stMetricValue"] {
            font-size: 1.8rem !important;
            color: #ffffff;
        }
        [data-testid="stMetricLabel"] {
            color: #00d4ff !important;
            font-weight: bold;
        }
        </style>
    """, unsafe_allow_html=True)

    st.title("🛡️ Deep-Scan Forensic Ledger")
    st.caption("Real-time cryptographic audit trail for cardiac data access.")
    st.divider()

    # 1. Data Retrieval
    df = get_audit_logs()

    if df.empty:
        st.info("The forensic ledger is currently empty. System activity will appear here once users interact with the platform.")
        return

    # Ensure timestamp is datetime for accurate time-series plotting
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    # 2. Executive Summary Metrics (Wrapped in custom CSS containers)
    c1, c2, c3, c4 = st.columns(4)
    
    with c1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Total Events", len(df))
        st.markdown('</div>', unsafe_allow_html=True)
        
    with c2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Active Identities", df['username'].nunique())
        st.markdown('</div>', unsafe_allow_html=True)
        
    with c3:
        anomalies = len(df[df['action'].str.contains('FAILED|ERROR|UNAUTHORIZED', case=False, na=False)])
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Security Alerts", anomalies, delta=anomalies, delta_color="inverse")
        st.markdown('</div>', unsafe_allow_html=True)
        
    with c4:
        activity_span = (df['timestamp'].max() - df['timestamp'].min()).days
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Audit Span", f"{activity_span} Days")

    st.divider()

    # 3. Temporal Activity Analysis (The "When")
    st.subheader("📈 Temporal Activity Frequency")
    # Grouping by hour to see activity spikes for forensic load analysis
    time_chart = df.set_index('timestamp').resample('H').size().reset_index(name='count')
    fig_line = px.line(time_chart, x='timestamp', y='count', 
                       title="System Load Over Time (Hourly Distribution)", 
                       line_shape="spline", 
                       render_mode="svg")
    fig_line.update_traces(line_color='#00d4ff', fill='tozeroy')
    fig_line.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig_line, use_container_width=True)

    # 4. Role & Action Distribution (The "Who" and "What")
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Identity Distribution")
        # Sunburst charts effectively show the hierarchy of Role -> Specific Username
        fig_pie = px.sunburst(df, path=['role', 'username'], color='role',
                              color_discrete_map={'doctor':'#3498db', 'technician':'#e67e22', 'patient':'#2ecc71', 'admin':'#f1c40f'})
        st.plotly_chart(fig_pie, use_container_width=True)

    with col2:
        st.subheader("Event Classification")
        fig_bar = px.bar(df['action'].value_counts().reset_index(), 
                         x='index', y='action', color='index',
                         labels={'index': 'Action Type', 'action': 'Count'})
        fig_bar.update_layout(showlegend=False, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_bar, use_container_width=True)

    # 5. Live Forensic Stream & Master Ledger
    st.divider()
    tab1, tab2 = st.tabs(["🔥 Live Audit Stream", "📂 Master Data Table"])

    with tab1:
        st.write("Displaying the most recent 15 system operations:")
        for _, row in df.head(15).iterrows():
            # Color-coding the status for immediate visual feedback
            status_color = "🔴" if any(word in row['action'].upper() for word in ['FAILED', 'ERROR', 'UNAUTHORIZED']) else "🟢"
            with st.expander(f"{status_color} {row['action']} by {row['username']} ({row['timestamp'].strftime('%H:%M:%S')})"):
                st.write(f"**Full Timestamp:** {row['timestamp']}")
                st.write(f"**Actor Role:** {row['role'].capitalize()}")
                st.write(f"**Operation Details:** {row['details']}")
                if status_color == "🔴":
                    st.error("🚨 SECURITY ALERT: This event was flagged for immediate forensic review.")

    with tab2:
        st.subheader("Master Data Export & Query")
        # Essential for security audits
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Export Full Audit Trail (CSV)", 
            data=csv, 
            file_name=f"deep_scan_audit_{pd.Timestamp.now().strftime('%Y%m%d')}.csv", 
            mime="text/csv",
            use_container_width=True
        )
        
        search_query = st.text_input("🔍 Filter records by Username, Action, or Details...")
        
        if search_query:
            filtered_df = df[df.astype(str).apply(lambda x: x.str.contains(search_query, case=False)).any(axis=1)]
            st.dataframe(filtered_df, use_container_width=True, hide_index=True)
        else:
            st.dataframe(df, use_container_width=True, hide_index=True)

if __name__ == "__main__":
    show()