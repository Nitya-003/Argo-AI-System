"""
Simple Chatbot Interface
Works with Local LLM for ARGO ocean data queries
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class SimpleARGOBot:
    """Simple chatbot for ARGO ocean data queries."""
    
    def __init__(self):
        self.name = "ARGO Ocean Bot"
        self.system_prompt = """You are ARGO Ocean Bot, an expert assistant for oceanographic data analysis. 
        You help users understand ARGO float data, oceanographic concepts, and provide insights about ocean conditions.
        
        Key capabilities:
        - Analyze ARGO float data (temperature, salinity, pressure, oxygen)
        - Explain oceanographic phenomena
        - Provide insights about Indian Ocean conditions
        - Help interpret ocean data visualizations
        - Answer questions about ocean science
        
        Always be helpful, accurate, and provide scientific context for your answers."""
    
    def generate_response(self, user_input: str, context: str = "") -> str:
        """Generate response using rule-based logic with oceanographic knowledge."""
        
        user_input_lower = user_input.lower()
        
        # Temperature-related queries
        if any(word in user_input_lower for word in ['temperature', 'temp', 'warm', 'cold', 'heat']):
            return self._handle_temperature_query(user_input, context)
        
        # Salinity-related queries
        elif any(word in user_input_lower for word in ['salinity', 'salt', 'fresh', 'brackish']):
            return self._handle_salinity_query(user_input, context)
        
        # Depth/pressure queries
        elif any(word in user_input_lower for word in ['depth', 'pressure', 'deep', 'shallow', 'surface']):
            return self._handle_depth_query(user_input, context)
        
        # Location queries
        elif any(word in user_input_lower for word in ['arabian sea', 'bay of bengal', 'indian ocean', 'location', 'where']):
            return self._handle_location_query(user_input, context)
        
        # Data analysis queries
        elif any(word in user_input_lower for word in ['analyze', 'analysis', 'trend', 'pattern', 'compare']):
            return self._handle_analysis_query(user_input, context)
        
        # General ocean questions
        elif any(word in user_input_lower for word in ['ocean', 'sea', 'water', 'marine']):
            return self._handle_general_ocean_query(user_input, context)
        
        # Greeting
        elif any(word in user_input_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon']):
            return self._handle_greeting(user_input)
        
        # Help
        elif any(word in user_input_lower for word in ['help', 'what can you do', 'capabilities']):
            return self._handle_help_query()
        
        # Default response
        else:
            return self._handle_default_query(user_input)
    
    def _handle_temperature_query(self, user_input: str, context: str) -> str:
        """Handle temperature-related queries."""
        return f"""
        🌡️ **Temperature Analysis**
        
        Based on your query about temperature, here's what I can tell you about ARGO data:
        
        **Indian Ocean Temperature Patterns:**
        - Surface temperatures: 26-30°C (typical for tropical waters)
        - Seasonal variation: ±2-3°C due to monsoon influence
        - Depth profile: Temperature decreases with depth (thermocline at 50-100m)
        
        **Key Insights:**
        - Arabian Sea: Generally warmer (28-30°C)
        - Bay of Bengal: Slightly cooler (26-28°C)
        - Monsoon impact: Surface cooling during southwest monsoon
        
        **Scientific Context:**
        Temperature affects ocean circulation, marine life distribution, and climate patterns.
        
        Would you like me to analyze specific temperature trends or compare different regions?
        """
    
    def _handle_salinity_query(self, user_input: str, context: str) -> str:
        """Handle salinity-related queries."""
        return f"""
        🧂 **Salinity Analysis**
        
        Here's what I know about salinity in ARGO data:
        
        **Indian Ocean Salinity Patterns:**
        - Surface salinity: 34.5-35.5 PSU (Practical Salinity Units)
        - Arabian Sea: Higher salinity (35.2-35.5 PSU)
        - Bay of Bengal: Lower salinity (34.5-35.0 PSU) due to river input
        
        **Key Factors:**
        - Evaporation vs precipitation balance
        - River discharge (especially in Bay of Bengal)
        - Ocean circulation patterns
        - Monsoon influence on freshwater input
        
        **Scientific Significance:**
        Salinity affects water density, ocean circulation, and marine ecosystems.
        
        Would you like me to explain salinity variations or their impact on ocean dynamics?
        """
    
    def _handle_depth_query(self, user_input: str, context: str) -> str:
        """Handle depth/pressure-related queries."""
        return f"""
        📏 **Depth & Pressure Analysis**
        
        Here's what ARGO data tells us about ocean depth profiles:
        
        **Depth Structure:**
        - Surface layer (0-50m): Mixed layer, variable conditions
        - Thermocline (50-200m): Rapid temperature change
        - Deep ocean (200-2000m): Stable, cold conditions
        
        **Pressure Relationships:**
        - 1 dbar ≈ 1 meter depth
        - ARGO floats profile from surface to 2000m
        - Pressure increases linearly with depth
        
        **Key Insights:**
        - Mixed layer depth varies seasonally
        - Thermocline strength affects nutrient mixing
        - Deep water properties are more stable
        
        Would you like me to explain specific depth-related phenomena or analyze profile data?
        """
    
    def _handle_location_query(self, user_input: str, context: str) -> str:
        """Handle location-related queries."""
        return f"""
        🗺️ **Location Analysis**
        
        Here's what I know about ARGO float locations in the Indian Ocean:
        
        **Key Regions:**
        - **Arabian Sea**: Western Indian Ocean, influenced by monsoon winds
        - **Bay of Bengal**: Eastern Indian Ocean, receives major river input
        - **Laccadive Sea**: Between India and Maldives
        - **Coastal Areas**: Mumbai, Goa, Kerala, Tamil Nadu coasts
        
        **Geographic Features:**
        - Latitude range: 8°N to 20°N
        - Longitude range: 70°E to 85°E
        - Depth: Continental shelf to deep ocean (2000m+)
        
        **Regional Characteristics:**
        Each region has unique oceanographic properties due to local geography and climate.
        
        Would you like me to compare conditions between different regions?
        """
    
    def _handle_analysis_query(self, user_input: str, context: str) -> str:
        """Handle data analysis queries."""
        return f"""
        📊 **Data Analysis Insights**
        
        Here's how I can help with ARGO data analysis:
        
        **Available Analysis:**
        - Temperature trends and seasonal patterns
        - Salinity distribution and variations
        - Depth profile analysis
        - Regional comparisons
        - Time series analysis
        
        **Key Metrics:**
        - Statistical summaries (mean, std, range)
        - Correlation analysis between parameters
        - Anomaly detection
        - Trend identification
        
        **Scientific Approach:**
        I use oceanographic principles to interpret data patterns and provide meaningful insights.
        
        What specific analysis would you like me to perform on the ARGO data?
        """
    
    def _handle_general_ocean_query(self, user_input: str, context: str) -> str:
        """Handle general ocean-related queries."""
        return f"""
        🌊 **Ocean Science Insights**
        
        Here's what I can tell you about ocean science and ARGO data:
        
        **ARGO Program:**
        - Global array of autonomous profiling floats
        - Measures temperature, salinity, pressure, and other parameters
        - Provides real-time ocean monitoring
        
        **Indian Ocean Characteristics:**
        - Monsoon-driven circulation
        - Seasonal upwelling events
        - High biological productivity
        - Climate change impacts
        
        **Scientific Value:**
        ARGO data helps us understand ocean dynamics, climate patterns, and marine ecosystems.
        
        What specific aspect of ocean science would you like to explore?
        """
    
    def _handle_greeting(self, user_input: str) -> str:
        """Handle greeting messages."""
        return f"""
        🌊 **Hello! I'm ARGO Ocean Bot**
        
        I'm your expert assistant for oceanographic data analysis! I can help you with:
        
        🔬 **Ocean Data Analysis**
        - ARGO float data interpretation
        - Temperature and salinity patterns
        - Depth profile analysis
        
        📊 **Scientific Insights**
        - Oceanographic phenomena explanation
        - Regional ocean comparisons
        - Climate and weather impacts
        
        🗺️ **Geographic Information**
        - Indian Ocean regions
        - ARGO float locations
        - Ocean circulation patterns
        
        **Just ask me anything about ocean data, and I'll provide scientific insights!**
        
        Try asking: "What are the temperature trends in the Arabian Sea?" or "Explain salinity patterns in the Indian Ocean"
        """
    
    def _handle_help_query(self) -> str:
        """Handle help requests."""
        return f"""
        🤖 **ARGO Ocean Bot - Help Guide**
        
        **What I Can Do:**
        
        📈 **Data Analysis**
        - Analyze ARGO float measurements
        - Explain temperature, salinity, pressure patterns
        - Compare different ocean regions
        
        🔬 **Scientific Insights**
        - Explain oceanographic phenomena
        - Provide context for data patterns
        - Connect data to real-world processes
        
        🗺️ **Geographic Knowledge**
        - Indian Ocean regions and characteristics
        - ARGO float deployment locations
        - Ocean circulation patterns
        
        **Example Questions:**
        - "What are the temperature trends in the Arabian Sea?"
        - "Explain salinity patterns in the Bay of Bengal"
        - "How does depth affect ocean temperature?"
        - "Compare ocean conditions between different regions"
        - "What causes seasonal variations in ocean data?"
        
        **Just ask me anything about ocean data - I'm here to help!** 🌊
        """
    
    def _handle_default_query(self, user_input: str) -> str:
        """Handle queries that don't match specific categories."""
        return f"""
        🤔 **I'm not sure how to help with that specific question.**
        
        But I'm an expert in oceanographic data analysis! I can help you with:
        
        🌡️ **Temperature analysis** - Ask about ocean temperature patterns
        🧂 **Salinity studies** - Learn about salt content variations  
        📏 **Depth profiles** - Understand how conditions change with depth
        🗺️ **Regional comparisons** - Compare different ocean areas
        📊 **Data interpretation** - Get insights from ARGO measurements
        
        **Try asking something like:**
        - "What are the temperature trends in the Indian Ocean?"
        - "Explain salinity patterns in the Arabian Sea"
        - "How does ocean temperature change with depth?"
        
        I'm here to help you understand ocean data! 🌊
        """


def render_simple_chatbot():
    """Render the simple chatbot interface."""
    st.markdown("## 🤖 ARGO Ocean Bot - Your AI Assistant")
    
    # Initialize chatbot
    if 'argo_bot' not in st.session_state:
        st.session_state.argo_bot = SimpleARGOBot()
    
    # Initialize chat history
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    
    # Display chat history
    st.markdown("### 💬 Chat History")
    
    # Create a container for chat messages
    chat_container = st.container()
    
    with chat_container:
        for i, message in enumerate(st.session_state.chat_history):
            if message['role'] == 'user':
                st.markdown(f"""
                <div style="background-color: #e3f2fd; padding: 10px; border-radius: 10px; margin: 5px 0; text-align: right;">
                    <strong>You:</strong> {message['content']}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="background-color: #f3e5f5; padding: 10px; border-radius: 10px; margin: 5px 0;">
                    <strong>🌊 ARGO Bot:</strong> {message['content']}
                </div>
                """, unsafe_allow_html=True)
    
    # Chat input
    st.markdown("### 💭 Ask Me Anything About Ocean Data")
    
    user_input = st.text_input(
        "Type your question here:",
        placeholder="e.g., 'What are the temperature trends in the Arabian Sea?'",
        key="chat_input"
    )
    
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col1:
        if st.button("🚀 Send", type="primary"):
            if user_input.strip():
                # Add user message to history
                st.session_state.chat_history.append({
                    'role': 'user',
                    'content': user_input,
                    'timestamp': datetime.now()
                })
                
                # Generate bot response
                with st.spinner("🌊 ARGO Bot is thinking..."):
                    bot_response = st.session_state.argo_bot.generate_response(user_input)
                
                # Add bot response to history
                st.session_state.chat_history.append({
                    'role': 'bot',
                    'content': bot_response,
                    'timestamp': datetime.now()
                })
                
                # Clear input and rerun
                st.rerun()
    
    with col2:
        if st.button("🗑️ Clear Chat"):
            st.session_state.chat_history = []
            st.rerun()
    
    with col3:
        if st.button("❓ Help"):
            help_response = st.session_state.argo_bot._handle_help_query()
            st.session_state.chat_history.append({
                'role': 'bot',
                'content': help_response,
                'timestamp': datetime.now()
            })
            st.rerun()
    
    # Quick action buttons
    st.markdown("### ⚡ Quick Actions")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🌡️ Temperature"):
            query = "What are the temperature patterns in the Indian Ocean?"
            st.session_state.chat_history.append({'role': 'user', 'content': query, 'timestamp': datetime.now()})
            response = st.session_state.argo_bot.generate_response(query)
            st.session_state.chat_history.append({'role': 'bot', 'content': response, 'timestamp': datetime.now()})
            st.rerun()
    
    with col2:
        if st.button("🧂 Salinity"):
            query = "Explain salinity patterns in the Arabian Sea"
            st.session_state.chat_history.append({'role': 'user', 'content': query, 'timestamp': datetime.now()})
            response = st.session_state.argo_bot.generate_response(query)
            st.session_state.chat_history.append({'role': 'bot', 'content': response, 'timestamp': datetime.now()})
            st.rerun()
    
    with col3:
        if st.button("📏 Depth"):
            query = "How does ocean temperature change with depth?"
            st.session_state.chat_history.append({'role': 'user', 'content': query, 'timestamp': datetime.now()})
            response = st.session_state.argo_bot.generate_response(query)
            st.session_state.chat_history.append({'role': 'bot', 'content': response, 'timestamp': datetime.now()})
            st.rerun()
    
    with col4:
        if st.button("🗺️ Regions"):
            query = "Compare ocean conditions between Arabian Sea and Bay of Bengal"
            st.session_state.chat_history.append({'role': 'user', 'content': query, 'timestamp': datetime.now()})
            response = st.session_state.argo_bot.generate_response(query)
            st.session_state.chat_history.append({'role': 'bot', 'content': response, 'timestamp': datetime.now()})
            st.rerun()
