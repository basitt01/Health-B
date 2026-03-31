import streamlit as st
import sqlite3
import pandas as pd
import logging
import time
from typing import Optional, Dict, Any

DB_NAME = 'cardiac.db'

# Configure logging for forensic traceability
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# ==========================================
# 1. CORE AUTHENTICATION LOGIC
# ==========================================

def verify_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    """Checks the database for a matching username and password."""
    try:
        with sqlite3.connect(DB_NAME) as conn:
            query = "SELECT username, role, full_name FROM users WHERE username = ? AND password = ?"
            df = pd.read_sql_query(query, conn, params=(username, password))
            
            if not df.empty:
                return df.iloc[0].to_dict()
            return None
    except sqlite3.Error as e:
        logging.error(f"Auth DB Error: {e}")
        st.error("⚠️ Secure database connection failed.")
        return None

# ==========================================
# 2. LOGIN & REGISTRATION UI (TABS)
# ==========================================

def login_form():
    """Renders the Deep-Scan Login & Registration Terminal."""
    st.markdown("""
        <div style='text-align: center; padding: 2rem 0;'>
            <h1 style='color: #00d4ff; font-family: monospace; letter-spacing: 2px;'>🫀 DEEP-SCAN</h1>
            <p style='color: #8b949e;'>Forensic Cardiac Intelligence Portal</p>
        </div>
    """, unsafe_allow_html=True)

    _, col, _ = st.columns([1, 1.5, 1])
    
    with col:
        # Separate authorized entry from new identity creation
        tab1, tab2 = st.tabs(["🔒 AUTHORIZED LOGIN", "📝 REGISTER CREDENTIALS"])

        # --- TAB 1: LOGIN ---
        with tab1:
            with st.form("login_gate"):
                st.markdown("<h4 style='text-align: center; color: #c9d1d9;'>ACCESS REQUIRED</h4>", unsafe_allow_html=True)
                user = st.text_input("Username").strip()
                pw = st.text_input("Password", type="password")
                submit = st.form_submit_button("Initiate Secure Uplink", use_container_width=True, type="primary")

                if submit:
                    with st.spinner("Verifying..."):
                        time.sleep(0.6) # Artificial security delay
                        user_data = verify_user(user, pw)
                        
                        if user_data:
                            st.session_state.update({
                                'logged_in': True,
                                'username': user_data['username'],
                                'role': user_data['role'],
                                'full_name': user_data['full_name']
                            })
                            st.success(f"Access Granted. Welcome, {user_data['full_name']}.")
                            time.sleep(0.5)
                            st.rerun()
                        else:
                            st.error("Invalid Credentials. Access Denied.")

        # --- TAB 2: REGISTRATION ---
        with tab2:
            with st.form("registration_gate"):
                st.markdown("<h4 style='text-align: center; color: #c9d1d9;'>IDENTITY CREATION</h4>", unsafe_allow_html=True)
                new_user = st.text_input("New Username ID").strip()
                new_pw = st.text_input("New Password", type="password")
                new_name = st.text_input("Full Legal Name")
                new_role = st.selectbox("Assigned Role", ["patient", "technician", "doctor", "admin"])
                reg_submit = st.form_submit_button("Create Forensic Identity", use_container_width=True)

                if reg_submit:
                    if new_user and new_pw and new_name:
                        try:
                            with sqlite3.connect(DB_NAME) as conn:
                                cursor = conn.cursor()
                                cursor.execute(
                                    "INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)", 
                                    (new_user, new_pw, new_role, new_name)
                                )
                                conn.commit()
                            st.success("Identity registered in ledger. You may now login.")
                            logging.info(f"New user registered: {new_user} as {new_role}")
                        except sqlite3.IntegrityError:
                            st.error("Credential ID already exists in the ledger.")
                        except Exception as e:
                            st.error(f"Registration Error: {e}")
                    else:
                        st.warning("All forensic fields are required.")

# ==========================================
# 3. THE NUCLEAR LOGOUT
# ==========================================

def logout():
    """
    Clears all temporary session data, caches, and AI objects 
    to ensure total isolation between different user logins.
    """
    # Clear data caches to prevent ghost data bleed
    st.cache_data.clear()
    
    # Capture and delete all session keys
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    
    # Reset to the login screen
    st.rerun()