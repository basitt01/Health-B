import streamlit as st
import time
from auth import login_form, logout
from views import doctor_view, tech_view, patient_view, admin_view
from database import get_chat_history, save_chat_message

# ==========================================
# 1. Global Page Configuration & CSS
# ==========================================
st.set_page_config(
    page_title="Deep-Scan | Cardiac Forensic Terminal",
    page_icon="🫀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced Deep-Scan Custom Styling
st.markdown("""
    <style>
    .stApp { background-color: #0e1117; }
    [data-testid="stSidebar"] { background-color: #161b22; border-right: 1px solid #30363d; }
    
    /* Sleeker Status Box */
    .status-box { 
        padding: 12px; 
        border-radius: 6px; 
        border-left: 4px solid #00d4ff; 
        background: #1c2128; 
        margin-bottom: 15px; 
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    
    /* Polished Chat Messages */
    .stChatMessage { padding: 0.75rem; font-size: 0.9rem; border-radius: 8px; }
    
    /* Custom Button Styling for Terminate */
    div[data-testid="stButton"] button {
        transition: all 0.3s ease;
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 2. Session State Initialization
# ==========================================
def init_session():
    if 'logged_in' not in st.session_state:
        st.session_state.update({
            'logged_in': False,
            'username': None,
            'role': None,
            'full_name': "User",
            'session_start': time.time()
        })

# ==========================================
# 3. Component: Cardia-AI Chat Interface
# ==========================================
def render_cardia_ai():
    st.subheader("🤖 Cardia-AI")
    
    api_key = st.secrets.get("GEMINI_API_KEY")
    if not api_key:
        st.error("🔑 API Key Missing in Streamlit Secrets.")
        return

    try:
        # LOAD & RESTORE: Only if the session is brand new
        if "active_chat" not in st.session_state:
            from utils.chat_utils import initialize_chat_session
            
            with st.spinner("Syncing neural pathways..."):
                old_logs = get_chat_history(st.session_state.username)
                st.session_state.active_chat = initialize_chat_session(api_key, old_logs)

        with st.expander("🗨️ Clinical Assistant", expanded=False):
            # Display chat history safely
            for message in st.session_state.active_chat.history:
                role = "user" if message.role == "user" else "assistant"
                with st.chat_message(role):
                    try:
                        st.markdown(message.parts[0].text)
                    except IndexError:
                        st.caption("*[Non-text payload]*")

            # Handle New Input
            if prompt := st.chat_input("Query forensic database..."):
                # Echo user input
                with st.chat_message("user"):
                    st.markdown(prompt)
                
                # Save user query
                save_chat_message(st.session_state.username, "user", prompt)
                
                # Fetch and display AI response with loading state
                with st.chat_message("assistant"):
                    with st.spinner("Analyzing data..."):
                        from utils.chat_utils import get_chat_response
                        response = get_chat_response(st.session_state.active_chat, prompt)
                        st.markdown(response)
                
                # Save AI response & refresh
                save_chat_message(st.session_state.username, "assistant", response)
                st.rerun() 

    except Exception as e:
        st.error(f"AI Sync Error: {str(e)}")

# ==========================================
# 4. Application Routing
# ==========================================
def main():
    init_session()

    if not st.session_state['logged_in']:
        login_form()
        return

    # --- AUTHENTICATED SIDEBAR ---
    with st.sidebar:
        # Header
        col1, col2 = st.columns([1, 4])
        with col1:
            st.image("https://cdn-icons-png.flaticon.com/512/822/822118.png", width=45)
        with col2:
            st.title("Deep-Scan")
        
        # Identity Card
        st.markdown(f"""
        <div class="status-box">
            <small style='color: #8b949e; font-weight: bold;'>SECURE SESSION</small><br>
            <span style='font-size: 1.1em;'><strong>{st.session_state.full_name}</strong></span><br>
            <code style='color: #58a6ff; background: transparent; padding: 0;'>{str(st.session_state.role).upper()}</code>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        # Render AI Assistant
        render_cardia_ai()

        # Security Controls
        st.markdown("<br>" * 2, unsafe_allow_html=True)
        if st.button("🔴 Terminate Session", use_container_width=True, type="primary"):
            logout()
            st.rerun()

    # --- MAIN VIEW CONTENT ---
    # Uptime Tracker (Enhanced Formatting)
    elapsed = int(time.time() - st.session_state.session_start)
    hours, rem = divmod(elapsed, 3600)
    minutes, seconds = divmod(rem, 60)
    uptime_str = f"{hours}h {minutes}m {seconds}s" if hours > 0 else f"{minutes}m {seconds}s"
    st.caption(f"🟢 Terminal Active | Uptime: {uptime_str}")

    # Role-Based View Routing
    views = {
        'doctor': doctor_view,
        'technician': tech_view,
        'patient': patient_view,
        'admin': admin_view
    }
    
    current_view = views.get(st.session_state.role)
    if current_view and hasattr(current_view, 'show'):
        current_view.show()
    else:
        st.error("⚠️ Role Unrecognized or View Missing. Contact System Administrator.")

    st.sidebar.caption("v3.2.0-persistent | SRM Forensic") 

if __name__ == "__main__":
    main()