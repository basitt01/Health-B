import google.generativeai as genai
import sqlite3
import pandas as pd
import streamlit as st
import json
import logging
from typing import List, Dict, Optional, Any

DB_NAME = 'cardiac.db'

# Configure basic logging for debugging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# ==========================================
# 1. AGENTIC TOOLS (Database Bridge)
# ==========================================

def query_patient_history(username: str) -> str:
    """Retrieves the last 5 heart rate and risk records for a specific patient."""
    try:
        # Context manager ensures connection closes automatically, even on errors
        with sqlite3.connect(DB_NAME) as conn:
            query = """
                SELECT heart_rate, risk_prob, timestamp 
                FROM patient_data 
                WHERE username = ? COLLATE NOCASE 
                ORDER BY timestamp DESC LIMIT 5
            """
            df = pd.read_sql_query(query, conn, params=(username,))
            
        if df.empty:
            return json.dumps({"status": "no_data", "message": f"No records found for '{username}'."})
        return df.to_json(orient='records', date_format='iso')
        
    except sqlite3.Error as e:
        logging.error(f"DB Error in query_patient_history: {e}")
        return json.dumps({"status": "error", "message": "Database connection failed."})

def get_system_stats() -> str:
    """Retrieves high-level platform statistics for Admin/Doctor overviews."""
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM patient_data")
            total_records = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(DISTINCT username) FROM users")
            total_users = cursor.fetchone()[0]
            
        return json.dumps({
            "status": "success", 
            "total_records": total_records, 
            "total_users": total_users
        })
        
    except sqlite3.Error as e:
        logging.error(f"DB Error in get_system_stats: {e}")
        return json.dumps({"status": "error", "message": "Failed to retrieve system stats."})

def get_high_risk_patients() -> str:
    """Retrieves patients whose LATEST heart rate exceeded 100 BPM."""
    try:
        with sqlite3.connect(DB_NAME) as conn:
            query = """
                SELECT pd.username, pd.heart_rate, pd.timestamp
                FROM patient_data pd
                INNER JOIN (
                    SELECT username, MAX(timestamp) AS latest 
                    FROM patient_data 
                    GROUP BY username
                ) lr ON pd.username = lr.username AND pd.timestamp = lr.latest
                WHERE pd.heart_rate > 100 
                ORDER BY pd.heart_rate DESC LIMIT 10
            """
            df = pd.read_sql_query(query, conn)
            
        if df.empty:
            return json.dumps({"status": "clear", "message": "No high-risk patients currently detected."})
        return df.to_json(orient='records')
        
    except sqlite3.Error as e:
        logging.error(f"DB Error in get_high_risk_patients: {e}")
        return json.dumps({"status": "error", "message": "Failed to fetch high-risk data."})

# ==========================================
# 2. AGENT INITIALIZATION & MEMORY
# ==========================================

def initialize_chat_session(api_key: str, existing_history: Optional[List[Dict[str, Any]]] = None):
    """
    Initializes Gemini with tools, injects system prompt, and restores memory.
    """
    genai.configure(api_key=api_key)
    
    # Bundle available tools
    tools = [query_patient_history, get_system_stats, get_high_risk_patients]

    # Safely fetch current session context
    u_name = st.session_state.get('username', 'Unknown')
    u_role = st.session_state.get('role', 'patient').upper()
    u_full = st.session_state.get('full_name', 'User')

    # Construct strict system prompt
    system_prompt = f"""
    You are 'Cardia-AI', a Forensic Clinical Intelligence Assistant. 
    
    --- IDENTITY LOCK ---
    Active User: {u_full} ({u_name})
    Role: {u_role}

    --- RULES ---
    1. If the user refers to "me" or "my data", use username="{u_name}".
    2. PATIENTS can only see their own data. DOCTORS and ADMINS can see all data. Refuse unauthorized access gracefully.
    3. You have been provided with the user's PREVIOUS chat history. Use it to maintain conversational continuity.
    4. MANDATORY FOOTER: Always end clinical assessments with a medical disclaimer.
    """

    # Initialize Model Configuration
    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        tools=tools,
        system_instruction=system_prompt
    )

    # Convert standard DB history format to Gemini's strict schema
    history_parts = []
    if existing_history:
        for msg in existing_history:
            # Skip malformed logs to prevent initialization crashes
            if 'role' not in msg or 'content' not in msg:
                continue
                
            # Map database roles to Gemini roles ('user' -> 'user', 'assistant' -> 'model')
            role = "user" if msg['role'] == "user" else "model"
            history_parts.append({
                "role": role, 
                "parts": [msg['content']]
            })

    # Start and return the persistent chat object
    return model.start_chat(
        history=history_parts, 
        enable_automatic_function_calling=True
    )

# ==========================================
# 3. CHAT EXECUTION
# ==========================================

def get_chat_response(chat_session, user_input: str) -> str:
    """Sends a message to the persistent chat and returns the text response safely."""
    try:
        response = chat_session.send_message(user_input)
        
        # Ensure we actually got text back (helps catch blocked or empty payload issues)
        if response.text:
            return response.text
        else:
            return "⚠️ **Agent Warning:** The model processed the request but returned an empty text payload."
            
    except Exception as e:
        logging.error(f"Gemini API Error: {str(e)}")
        return f"⚠️ **Agent Error:** Neural sync failure. Please try your request again. Details: {str(e)}"