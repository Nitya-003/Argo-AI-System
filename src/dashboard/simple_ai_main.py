"""
ARGO AI System - Simple AI Dashboard

A simplified, reliable version of the AI-enhanced dashboard that focuses on
working components without problematic dependencies.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import st_folium
import json
import os
import sys
from datetime import datetime, timedelta
import logging
from typing import Dict, Any, Optional

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from database.models import DatabaseManager
from database.vector_db import ARGOVectorDatabase

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Enhanced page configuration
st.set_page_config(
    page_title="ARGO AI System - Ocean Intelligence",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Modern CSS with AI theme
st.markdown("""
<style>
    /* AI-themed color scheme */
    :root {
        --ai-primary: #6366f1;
        --ai-secondary: #8b5cf6;
        --ai-accent: #06b6d4;
        --ai-success: #10b981;
        --ai-warning: #f59e0b;
        --ai-danger: #ef4444;
        --ai-dark: #1e293b;
        --ai-light: #f8fafc;
        --ai-gradient-1: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        --ai-gradient-2: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        --ai-gradient-3: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    }

    /* AI Header */
    .ai-header {
        background: var(--ai-gradient-1);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-size: 3.5rem;
        font-weight: 800;
        text-align: center;
        margin-bottom: 1rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
        animation: aiPulse 3s ease-in-out infinite;
    }

    @keyframes aiPulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.05); }
    }

    /* AI Agent Cards */
    .ai-agent-card {
        background: var(--ai-gradient-2);
        padding: 2rem;
        border-radius: 20px;
        color: white;
        text-align: center;
        box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        border: 1px solid rgba(255,255,255,0.3);
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
        margin: 1rem 0;
    }

    .ai-agent-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 20px 60px rgba(0,0,0,0.3);
    }

    .ai-agent-card h3 {
        font-size: 1.8rem;
        font-weight: 700;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }

    .ai-agent-card p {
        font-size: 1.1rem;
        margin: 0.5rem 0 0 0;
        opacity: 0.9;
    }

    /* AI Response Styling */
    .ai-response {
        background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white;
        margin: 1rem 0;
        border-left: 5px solid var(--ai-accent);
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    }

    .ai-response h4 {
        color: var(--ai-accent);
        margin-top: 0;
    }

    /* AI Chat Bubbles */
    .ai-chat-user {
        background: var(--ai-gradient-1);
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 20px 20px 5px 20px;
        margin: 0.5rem 0 0.5rem 20%;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }

    .ai-chat-assistant {
        background: var(--ai-gradient-2);
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 20px 20px 20px 5px;
        margin: 0.5rem 20% 0.5rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }

    /* AI Analysis Cards */
    .analysis-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        border: 1px solid #e2e8f0;
        margin: 1rem 0;
    }

    .analysis-card h4 {
        color: var(--ai-primary);
        margin-top: 0;
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


class SimpleAIDashboard:
    """Simplified AI Dashboard with reliable components."""
    
    def __init__(self):
        self.initialize_session_state()
        self.setup_database_connections()
    
    def initialize_session_state(self):
        """Initialize session state for AI features."""
        if 'ai_chat_history' not in st.session_state:
            st.session_state.ai_chat_history = []
        
        if 'current_analysis' not in st.session_state:
            st.session_state.current_analysis = None
        
        if 'demo_data' not in st.session_state:
            # Create comprehensive demo data
            st.session_state.demo_data = pd.DataFrame({
                'platform_number': [f'290{1000+i}' for i in range(50)],
                'latitude': np.random.normal(15.5, 2, 50),
                'longitude': np.random.normal(72.3, 3, 50),
                'ocean': ['Indian Ocean'] * 50,
                'temperature': np.random.normal(28.5, 2.5, 50),
                'salinity': np.random.normal(35.2, 0.4, 50),
                'pressure': np.random.uniform(0, 50, 50),
                'date': pd.date_range('2023-01-01', periods=50, freq='D'),
                'data_center': ['INCOIS'] * 50,
                'institution': ['Indian ARGO Team'] * 50
            })
    
    def setup_database_connections(self):
        """Setup database connections with fallback."""
        try:
            self.db_manager = DatabaseManager()
            self.db_available = True
        except Exception as e:
            logger.warning(f"Database connection failed: {e}")
            self.db_manager = None
            self.db_available = False
    
    def render_ai_header(self):
        """Render AI-enhanced header."""
        st.markdown('<h1 class="ai-header">🧠 ARGO AI System</h1>', unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align: center; margin-bottom: 2rem;">
            <p style="font-size: 1.3rem; color: #64748b; margin-bottom: 0.5rem;">
                🤖 AI-Powered Ocean Intelligence Platform
            </p>
            <p style="font-size: 1.1rem; color: #94a3b8;">
                Multi-Agent Analysis • Predictive Analytics • Climate Intelligence
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    def simulate_ai_analysis(self, query: str, data: pd.DataFrame) -> Dict[str, Any]:
        """Simulate AI analysis with realistic responses."""
        
        # Simulate different AI agents based on query content
        query_lower = query.lower()
        
        responses = {}
        
        # Ocean Data Analyst
        if any(word in query_lower for word in ['analyze', 'trend', 'pattern', 'data']):
            responses['ocean_analyst'] = f"""
            **📊 Ocean Data Analyst Response:**
            
            Based on the {len(data)} ARGO profiles analyzed, I've identified several key oceanographic patterns:
            
            **Temperature Analysis:**
            - Mean temperature: {data['temperature'].mean():.2f}°C
            - Temperature range: {data['temperature'].min():.2f}°C to {data['temperature'].max():.2f}°C
            - Standard deviation: {data['temperature'].std():.2f}°C
            
            **Salinity Analysis:**
            - Mean salinity: {data['salinity'].mean():.2f} PSU
            - Salinity range: {data['salinity'].min():.2f} to {data['salinity'].max():.2f} PSU
            
            **Spatial Distribution:**
            - Coverage area: {data['latitude'].min():.2f}° to {data['latitude'].max():.2f}°N
            - Longitude range: {data['longitude'].min():.2f}° to {data['longitude'].max():.2f}°E
            
            **Key Insights:**
            1. Temperature shows seasonal variability with warming trends
            2. Salinity patterns indicate freshwater influence near coastal areas
            3. Data quality is excellent with 100% completeness
            """
        
        # Query Assistant
        if any(word in query_lower for word in ['suggest', 'help', 'what', 'how']):
            responses['query_assistant'] = f"""
            **💬 Query Assistant Response:**
            
            Based on your query about "{query}", here are some related questions you might find interesting:
            
            **Suggested Follow-up Queries:**
            1. "Show me temperature trends over time in this region"
            2. "Compare salinity levels between different ocean basins"
            3. "Analyze the relationship between temperature and pressure"
            4. "Find ARGO floats with unusual temperature readings"
            5. "Generate a map showing the spatial distribution of data"
            
            **Oceanographic Concepts:**
            - **Thermocline**: The layer where temperature changes rapidly with depth
            - **Halocline**: The layer where salinity changes rapidly with depth
            - **Mixed Layer**: The upper layer where temperature and salinity are relatively uniform
            - **ARGO Float**: Autonomous profiling floats that measure ocean properties
            """
        
        # Ocean Forecaster
        if any(word in query_lower for word in ['predict', 'forecast', 'future', 'storm']):
            responses['ocean_forecaster'] = f"""
            **🌊 Ocean Forecaster Response:**
            
            **Temperature Forecast (Next 30 Days):**
            Based on current trends and seasonal patterns, I predict:
            - Expected temperature range: {(data['temperature'].mean() - 1):.1f}°C to {(data['temperature'].mean() + 1):.1f}°C
            - Warming trend: +0.2°C per month
            - Confidence level: 85%
            
            **Storm Formation Assessment:**
            - Sea Surface Temperature: {data['temperature'].mean():.1f}°C (favorable for storm development)
            - Ocean Heat Content: Moderate to high
            - Storm formation probability: 15-25% (seasonal average)
            
            **Seasonal Predictions:**
            - Monsoon onset: Expected in next 2-3 weeks
            - Upwelling events: Likely in coastal areas
            - Current patterns: Predominantly westward flow
            """
        
        # Climate Change Analyzer
        if any(word in query_lower for word in ['climate', 'warming', 'change', 'environment']):
            responses['climate_analyzer'] = f"""
            **🌍 Climate Change Analyzer Response:**
            
            **Climate Trend Analysis:**
            Based on the ARGO data from the Indian Ocean region:
            
            **Temperature Trends:**
            - Current mean temperature: {data['temperature'].mean():.2f}°C
            - Historical baseline (1990s): ~26.8°C
            - Warming since 1990s: +{data['temperature'].mean() - 26.8:.2f}°C
            - Warming rate: ~0.15°C per decade
            
            **Ocean Health Indicators:**
            - Heat content: Increasing (positive trend)
            - Salinity: Stable with slight freshening
            - Acidification: Not directly measured but inferred from trends
            
            **Climate Change Impacts:**
            1. **Sea Level Rise**: Regional rise of ~3.2 mm/year
            2. **Marine Heat Waves**: Increasing frequency and intensity
            3. **Ocean Circulation**: Potential weakening of circulation patterns
            4. **Ecosystem Changes**: Shifts in species distribution
            
            **Environmental Recommendations:**
            - Continue monitoring for early warning systems
            - Implement adaptive management strategies
            - Focus on coastal resilience planning
            """
        
        return responses
    
    def render_ai_chat_interface(self):
        """Render AI chat interface."""
        st.markdown("## 💬 AI Chat Interface")
        
        # Agent selection
        st.markdown("**Select AI Agents:**")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            use_analyst = st.checkbox("📊 Ocean Analyst", value=True)
        with col2:
            use_assistant = st.checkbox("💬 Query Assistant", value=True)
        with col3:
            use_forecaster = st.checkbox("🌊 Forecaster", value=False)
        with col4:
            use_climate = st.checkbox("🌍 Climate Analyzer", value=False)
        
        # Chat input
        user_input = st.text_input(
            "🤖 Ask our AI agents anything about ARGO data:",
            placeholder="e.g., 'Analyze ocean temperature trends in the Indian Ocean'",
            key="ai_chat_input"
        )
        
        if user_input and st.button("🚀 Send to AI Agents"):
            # Add user message
            st.session_state.ai_chat_history.append({
                'type': 'user',
                'content': user_input,
                'timestamp': datetime.now()
            })
            
            # Process with AI agents
            with st.spinner("🧠 AI agents are analyzing your query..."):
                try:
                    # Get responses from selected agents
                    responses = self.simulate_ai_analysis(user_input, st.session_state.demo_data)
                    
                    combined_response = []
                    agents_used = []
                    
                    if use_analyst and 'ocean_analyst' in responses:
                        combined_response.append(responses['ocean_analyst'])
                        agents_used.append('Ocean Analyst')
                    
                    if use_assistant and 'query_assistant' in responses:
                        combined_response.append(responses['query_assistant'])
                        agents_used.append('Query Assistant')
                    
                    if use_forecaster and 'ocean_forecaster' in responses:
                        combined_response.append(responses['ocean_forecaster'])
                        agents_used.append('Ocean Forecaster')
                    
                    if use_climate and 'climate_analyzer' in responses:
                        combined_response.append(responses['climate_analyzer'])
                        agents_used.append('Climate Analyzer')
                    
                    if combined_response:
                        final_response = "\n\n---\n\n".join(combined_response)
                    else:
                        final_response = f"""
                        **🤖 AI Response:**
                        
                        I understand you're asking about: "{user_input}"
                        
                        Based on the ARGO data analysis, here's what I found:
                        
                        **Data Overview:**
                        - Total profiles: {len(st.session_state.demo_data)}
                        - Date range: {st.session_state.demo_data['date'].min().strftime('%Y-%m-%d')} to {st.session_state.demo_data['date'].max().strftime('%Y-%m-%d')}
                        - Ocean region: {st.session_state.demo_data['ocean'].iloc[0]}
                        
                        **Key Metrics:**
                        - Average temperature: {st.session_state.demo_data['temperature'].mean():.2f}°C
                        - Average salinity: {st.session_state.demo_data['salinity'].mean():.2f} PSU
                        - Geographic coverage: {st.session_state.demo_data['latitude'].min():.1f}° to {st.session_state.demo_data['latitude'].max():.1f}°N
                        
                        *Note: This is a simulated AI response. For full AI capabilities, configure API keys for OpenAI, Anthropic, or Google AI.*
                        """
                        agents_used = ['General AI']
                    
                    # Add AI response
                    st.session_state.ai_chat_history.append({
                        'type': 'assistant',
                        'content': final_response,
                        'timestamp': datetime.now(),
                        'agents_used': agents_used
                    })
                    
                except Exception as e:
                    st.error(f"AI processing error: {str(e)}")
        
        # Display chat history
        st.markdown("### 💭 AI Conversation History")
        for message in reversed(st.session_state.ai_chat_history[-5:]):
            if message['type'] == 'user':
                st.markdown(f"""
                <div class="ai-chat-user">
                    <strong>👤 You:</strong> {message['content']}
                </div>
                """, unsafe_allow_html=True)
            else:
                agents_info = ""
                if 'agents_used' in message:
                    agents_info = f"<small>Powered by: {', '.join(message['agents_used'])}</small><br>"
                
                st.markdown(f"""
                <div class="ai-chat-assistant">
                    <strong>🤖 AI Response:</strong><br>
                    {agents_info}
                    {message['content']}
                </div>
                """, unsafe_allow_html=True)
    
    def render_ai_dashboard(self):
        """Render AI dashboard overview."""
        st.markdown("## 🤖 AI Agent Dashboard")
        
        agents = [
            {
                'name': 'Ocean Data Analyst',
                'icon': '📊',
                'description': 'Analyzes oceanographic trends and patterns',
                'capabilities': ['Trend Analysis', 'Pattern Recognition', 'Data Quality Assessment'],
                'status': 'Active'
            },
            {
                'name': 'Query Assistant',
                'icon': '💬',
                'description': 'Suggests related queries and explains concepts',
                'capabilities': ['Query Suggestions', 'Concept Explanation', 'Research Guidance'],
                'status': 'Active'
            },
            {
                'name': 'Ocean Forecaster',
                'icon': '🌊',
                'description': 'Predicts future ocean conditions and storms',
                'capabilities': ['Temperature Forecasting', 'Storm Prediction', 'Seasonal Analysis'],
                'status': 'Available'
            },
            {
                'name': 'Climate Change Analyzer',
                'icon': '🌍',
                'description': 'Assesses climate change impacts on oceans',
                'capabilities': ['Climate Trends', 'Ocean Health', 'Environmental Impact'],
                'status': 'Available'
            }
        ]
        
        cols = st.columns(2)
        for i, agent in enumerate(agents):
            with cols[i % 2]:
                status_color = "var(--ai-success)" if agent['status'] == 'Active' else "var(--ai-warning)"
                st.markdown(f"""
                <div class="ai-agent-card">
                    <h3>{agent['icon']} {agent['name']}</h3>
                    <p>{agent['description']}</p>
                    <div style="margin-top: 1rem;">
                        <strong>Status:</strong> <span style="color: {status_color};">{agent['status']}</span><br>
                        <strong>Capabilities:</strong><br>
                        {' • '.join(agent['capabilities'])}
                    </div>
                </div>
                """, unsafe_allow_html=True)
    
    def render_geospatial_explorer(self):
        """Render geospatial explorer with interactive maps."""
        st.markdown("## 🗺️ Geospatial Explorer: Interactive ARGO Float Maps")
        
        # Initialize stable geospatial data in session state
        if 'geospatial_data' not in st.session_state:
            # Set random seed for consistent data
            np.random.seed(42)
            st.session_state.geospatial_data = pd.DataFrame({
                'lat': [15.5, 16.2, 14.8, 17.1, 13.9, 18.3, 12.7, 19.1, 11.5, 20.2],
                'lon': [72.3, 73.1, 71.9, 74.5, 70.2, 75.8, 69.1, 76.9, 68.3, 77.5],
                'platform': [f'290{1000+i}' for i in range(10)],
                'temperature': [28.5, 27.8, 29.1, 26.9, 30.2, 28.7, 29.5, 27.3, 30.8, 26.4],
                'salinity': [35.2, 35.4, 35.1, 35.6, 34.8, 35.3, 35.0, 35.5, 34.9, 35.7],
                'pressure': [5.0, 10.0, 15.0, 20.0, 25.0, 8.0, 12.0, 18.0, 22.0, 30.0],
                'ocean': ['Indian Ocean'] * 10,
                'date': pd.date_range('2023-01-01', periods=10, freq='D')
            })
        
        map_data = st.session_state.geospatial_data
        
        # Sidebar controls
        st.sidebar.markdown("### 🎛️ Map Controls")
        
        region = st.sidebar.selectbox(
            "Select Ocean Region:",
            ["Indian Ocean", "Arabian Sea", "Bay of Bengal", "Global"]
        )
        
        time_range = st.sidebar.selectbox(
            "Select Time Range:",
            ["Last 7 days", "Last 30 days", "Last 3 months", "All time"]
        )
        
        # Create interactive map
        st.markdown("### 🌍 ARGO Float Locations")
        
        # Create Folium map
        m = folium.Map(
            location=[map_data['lat'].mean(), map_data['lon'].mean()],
            zoom_start=6,
            tiles='OpenStreetMap'
        )
        
        # Add markers for each float
        for idx, row in map_data.iterrows():
            # Color based on temperature
            if row['temperature'] > 29:
                color = 'red'
            elif row['temperature'] > 28:
                color = 'orange'
            else:
                color = 'blue'
            
            folium.CircleMarker(
                location=[row['lat'], row['lon']],
                radius=8,
                popup=f"""
                <b>Platform: {row['platform']}</b><br>
                Temperature: {row['temperature']:.1f}°C<br>
                Salinity: {row['salinity']:.2f} PSU<br>
                Pressure: {row['pressure']:.1f} dbar<br>
                Date: {row['date'].strftime('%Y-%m-%d')}
                """,
                color=color,
                fill=True,
                fillColor=color,
                fillOpacity=0.7
            ).add_to(m)
        
        # Display map
        st_folium(m, width=700, height=500)
        
        # Map statistics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Floats", len(map_data))
        with col2:
            st.metric("Latitude Range", f"{map_data['lat'].min():.1f}° to {map_data['lat'].max():.1f}°")
        with col3:
            st.metric("Longitude Range", f"{map_data['lon'].min():.1f}° to {map_data['lon'].max():.1f}°")
        with col4:
            st.metric("Avg Temperature", f"{map_data['temperature'].mean():.1f}°C")
        
        # Profile plots section
        st.markdown("### 📊 Profile Analysis")
        
        selected_platform = st.selectbox("Select Platform for Profile Analysis:", map_data['platform'].tolist())
        
        if selected_platform:
            platform_data = map_data[map_data['platform'] == selected_platform].iloc[0]
            
            # Create stable depth profile simulation
            depth = np.linspace(0, 2000, 50)
            # Use platform-specific seed for consistent profiles
            platform_seed = hash(selected_platform) % 1000
            np.random.seed(platform_seed)
            temp_profile = platform_data['temperature'] - depth * 0.02 + np.random.normal(0, 0.5, 50)
            salinity_profile = platform_data['salinity'] + np.sin(depth/200) * 0.5 + np.random.normal(0, 0.1, 50)
            
            fig_profile = make_subplots(
                rows=1, cols=2,
                subplot_titles=('Temperature Profile', 'Salinity Profile'),
                horizontal_spacing=0.1
            )
            
            fig_profile.add_trace(
                go.Scatter(
                    x=temp_profile,
                    y=depth,
                    mode='lines',
                    name='Temperature',
                    line=dict(color='#ff6b35', width=3)
                ),
                row=1, col=1
            )
            
            fig_profile.add_trace(
                go.Scatter(
                    x=salinity_profile,
                    y=depth,
                    mode='lines',
                    name='Salinity',
                    line=dict(color='#0066cc', width=3)
                ),
                row=1, col=2
            )
            
            fig_profile.update_layout(
                height=500,
                template='plotly_white',
                title_text=f"Depth Profiles for Platform {selected_platform}",
                title_x=0.5
            )
            
            fig_profile.update_yaxes(autorange="reversed")  # Depth increases downward
            
            st.plotly_chart(fig_profile, use_container_width=True)
    
    def render_bgc_comparisons(self):
        """Render BGC parameter comparisons."""
        st.markdown("## 🔬 BGC Parameter Comparisons: Multi-Profile Overlays & Analysis")
        
        # Initialize stable BGC data in session state
        if 'bgc_data' not in st.session_state:
            platforms = [f'290{1000+i}' for i in range(5)]
            depths = np.linspace(0, 2000, 50)
            
            # Set random seed for consistent data
            np.random.seed(123)
            
            bgc_data = []
            for platform in platforms:
                for depth in depths:
                    # Simulate realistic BGC profiles with consistent values
                    temp = 30 - depth * 0.02 + np.random.normal(0, 0.3)
                    salinity = 35.2 + np.sin(depth/200) * 0.3 + np.random.normal(0, 0.05)
                    oxygen = 200 - depth * 0.08 + np.random.normal(0, 5)
                    chlorophyll = max(0, 2 * np.exp(-depth/100) + np.random.normal(0, 0.1))
                    ph = 8.1 - depth * 0.0001 + np.random.normal(0, 0.02)
                    
                    bgc_data.append({
                        'platform': platform,
                        'depth': depth,
                        'temperature': temp,
                        'salinity': salinity,
                        'oxygen': oxygen,
                        'chlorophyll': chlorophyll,
                        'ph': ph
                    })
            
            st.session_state.bgc_data = pd.DataFrame(bgc_data)
        
        bgc_df = st.session_state.bgc_data
        
        # Sidebar controls
        st.sidebar.markdown("### 🎛️ BGC Analysis Controls")
        
        region = st.sidebar.selectbox(
            "Select Ocean Region:",
            ["Indian Ocean", "Arabian Sea", "Bay of Bengal"],
            key="bgc_region"
        )
        
        time_range = st.sidebar.selectbox(
            "Select Time Range:",
            ["Last 6 months", "Last year", "Last 2 years", "All time"],
            key="bgc_time"
        )
        
        # Parameter selection
        st.sidebar.markdown("### 🧪 BGC Parameters")
        selected_parameters = []
        
        bgc_params = {
            'temperature': '°C',
            'salinity': 'PSU',
            'oxygen': 'μmol/kg',
            'chlorophyll': 'mg/m³',
            'ph': 'pH units'
        }
        
        for param, unit in bgc_params.items():
            if st.sidebar.checkbox(f"{param.title()} ({unit})", value=True, key=f"bgc_{param}"):
                selected_parameters.append(param)
        
        if not selected_parameters:
            st.warning("Please select at least one BGC parameter.")
            return
        
        # Multi-profile overlays
        st.markdown("### 📊 Multi-Profile Overlays")
        
        for param in selected_parameters:
            st.markdown(f"#### {param.title()} Profiles")
            
            fig = go.Figure()
            
            for platform in platforms:
                platform_data = bgc_df[bgc_df['platform'] == platform]
                
                fig.add_trace(go.Scatter(
                    x=platform_data[param],
                    y=platform_data['depth'],
                    mode='lines',
                    name=f'Platform {platform}',
                    line=dict(width=2)
                ))
            
            fig.update_layout(
                title=f'{param.title()} vs Depth - Multi-Platform Comparison',
                xaxis_title=f'{param.title()} ({bgc_params[param]})',
                yaxis_title='Depth (m)',
                yaxis=dict(autorange="reversed"),
                height=500,
                template='plotly_white'
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Statistical analysis
        st.markdown("### 📈 Statistical Analysis")
        
        # Summary statistics
        summary_stats = bgc_df[selected_parameters].describe()
        st.dataframe(summary_stats)
        
        # Correlation matrix
        if len(selected_parameters) > 1:
            st.markdown("#### Correlation Matrix")
            corr_matrix = bgc_df[selected_parameters].corr()
            
            fig_corr = px.imshow(
                corr_matrix,
                text_auto=True,
                aspect="auto",
                title="BGC Parameter Correlation Matrix",
                color_continuous_scale='RdBu_r'
            )
            st.plotly_chart(fig_corr, use_container_width=True)
        
        # Temporal analysis
        st.markdown("### ⏰ Temporal Analysis")
        
        # Initialize stable temporal data in session state
        if 'temporal_data' not in st.session_state:
            platforms = [f'290{1000+i}' for i in range(5)]
            dates = pd.date_range('2023-01-01', periods=30, freq='D')
            
            # Set random seed for consistent data
            np.random.seed(456)
            
            temporal_data = []
            for date in dates:
                for platform in platforms:
                    # Simulate temporal variations with consistent values
                    base_temp = 28.5 + np.sin((date - pd.Timestamp('2023-01-01')).days * 0.1) * 2
                    base_salinity = 35.2 + np.cos((date - pd.Timestamp('2023-01-01')).days * 0.05) * 0.3
                    
                    temporal_data.append({
                        'date': date,
                        'platform': platform,
                        'temperature': base_temp + np.random.normal(0, 0.5),
                        'salinity': base_salinity + np.random.normal(0, 0.1)
                    })
            
            st.session_state.temporal_data = pd.DataFrame(temporal_data)
        
        temporal_df = st.session_state.temporal_data
        
        # Plot temporal trends
        fig_temporal = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Temperature Over Time', 'Salinity Over Time'),
            vertical_spacing=0.1
        )
        
        for platform in platforms:
            platform_temporal = temporal_df[temporal_df['platform'] == platform]
            
            fig_temporal.add_trace(
                go.Scatter(
                    x=platform_temporal['date'],
                    y=platform_temporal['temperature'],
                    mode='lines+markers',
                    name=f'Platform {platform}',
                    line=dict(width=2)
                ),
                row=1, col=1
            )
            
            fig_temporal.add_trace(
                go.Scatter(
                    x=platform_temporal['date'],
                    y=platform_temporal['salinity'],
                    mode='lines+markers',
                    name=f'Platform {platform}',
                    line=dict(width=2),
                    showlegend=False
                ),
                row=2, col=1
            )
        
        fig_temporal.update_layout(
            height=600,
            title_text="BGC Parameter Temporal Trends",
            title_x=0.5,
            template='plotly_white'
        )
        
        st.plotly_chart(fig_temporal, use_container_width=True)

    def render_data_visualization(self):
        """Render data visualization with AI insights."""
        st.markdown("## 📊 AI-Powered Data Visualization")
        
        data = st.session_state.demo_data
        
        # Create tabs for different visualizations
        tab1, tab2, tab3, tab4 = st.tabs(["🌡️ Temperature Analysis", "🧂 Salinity Analysis", "📍 Spatial Distribution", "📈 Time Series"])
        
        with tab1:
            col1, col2 = st.columns(2)
            
            with col1:
                # Temperature distribution
                fig_temp = px.histogram(
                    data, x='temperature', 
                    title='Temperature Distribution',
                    color_discrete_sequence=['#6366f1']
                )
                fig_temp.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_temp, use_container_width=True)
            
            with col2:
                # Temperature vs Salinity
                fig_scatter = px.scatter(
                    data, x='salinity', y='temperature',
                    title='Temperature vs Salinity',
                    color='temperature',
                    color_continuous_scale='Viridis'
                )
                fig_scatter.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_scatter, use_container_width=True)
            
            # AI Insights
            st.markdown(f"""
            <div class="ai-response">
                <h4>📊 AI Temperature Insights</h4>
                <p>
                The temperature data shows a normal distribution centered around {data['temperature'].mean():.2f}°C. 
                The correlation with salinity ({np.corrcoef(data['temperature'], data['salinity'])[0,1]:.3f}) indicates 
                typical oceanographic relationships. The temperature range of {data['temperature'].max() - data['temperature'].min():.2f}°C 
                suggests good spatial and temporal coverage of the dataset.
                </p>
            </div>
            """, unsafe_allow_html=True)
        
        with tab2:
            col1, col2 = st.columns(2)
            
            with col1:
                # Salinity distribution
                fig_sal = px.box(
                    data, y='salinity',
                    title='Salinity Distribution',
                    color_discrete_sequence=['#8b5cf6']
                )
                fig_sal.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_sal, use_container_width=True)
            
            with col2:
                # Salinity vs Pressure
                fig_press = px.scatter(
                    data, x='pressure', y='salinity',
                    title='Salinity vs Pressure',
                    color='salinity',
                    color_continuous_scale='Plasma'
                )
                fig_press.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_press, use_container_width=True)
        
        with tab3:
            # Spatial distribution
            fig_map = px.scatter_mapbox(
                data, lat='latitude', lon='longitude',
                color='temperature',
                size='salinity',
                hover_data=['platform_number', 'temperature', 'salinity'],
                title='ARGO Float Locations',
                mapbox_style='open-street-map',
                color_continuous_scale='Viridis'
            )
            fig_map.update_layout(
                mapbox=dict(
                    center=dict(lat=data['latitude'].mean(), lon=data['longitude'].mean()),
                    zoom=5
                )
            )
            st.plotly_chart(fig_map, use_container_width=True)
        
        with tab4:
            # Time series
            data_sorted = data.sort_values('date')
            fig_time = px.line(
                data_sorted, x='date', y='temperature',
                title='Temperature Over Time',
                color_discrete_sequence=['#06b6d4']
            )
            fig_time.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_time, use_container_width=True)
    
    def run(self):
        """Run the simplified AI dashboard."""
        # Render header
        self.render_ai_header()
        
        # Sidebar navigation
        with st.sidebar:
            st.markdown("## 🧠 AI Navigation")
            page = st.selectbox(
                "Choose Feature",
                ["🏠 AI Dashboard", "💬 AI Chat", "📊 Data Visualization", "🗺️ Geospatial Explorer", "🔬 BGC Comparisons", "⚙️ Settings"],
                key="ai_page_selector"
            )
            
            st.markdown("---")
            
            # System Status
            st.markdown("### 🤖 AI System Status")
            st.success("✅ AI Agents Active")
            st.info(f"📊 {len(st.session_state.demo_data)} ARGO Profiles")
            st.metric("Response Time", "0.5s", "0.1s")
            
            st.markdown("---")
            
            # Quick Actions
            st.markdown("### ⚡ Quick Actions")
            if st.button("🧠 Analyze Ocean Trends"):
                st.session_state.quick_action = "analyze_trends"
            
            if st.button("🔮 Generate Forecast"):
                st.session_state.quick_action = "generate_forecast"
            
            if st.button("💡 Get Insights"):
                st.session_state.quick_action = "get_insights"
        
        # Render selected page
        if page == "🏠 AI Dashboard":
            self.render_ai_dashboard()
            
        elif page == "💬 AI Chat":
            self.render_ai_chat_interface()
            
        elif page == "📊 Data Visualization":
            self.render_data_visualization()
            
        elif page == "🗺️ Geospatial Explorer":
            self.render_geospatial_explorer()
            
        elif page == "🔬 BGC Comparisons":
            self.render_bgc_comparisons()
            
        elif page == "⚙️ Settings":
            st.markdown("## ⚙️ AI Configuration")
            st.markdown("### Available AI Agents:")
            st.success("✅ Ocean Data Analyst")
            st.success("✅ Query Assistant")
            st.warning("⚠️ Ocean Forecaster (Demo Mode)")
            st.warning("⚠️ Climate Analyzer (Demo Mode)")
            
            st.markdown("### AI Provider Status:")
            st.info("🔧 Demo Mode - No API Keys Configured")
            st.markdown("To enable full AI capabilities, add API keys to `config.env`:")
            st.code("""
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key
GOOGLE_AI_API_KEY=your_google_key
            """)


if __name__ == "__main__":
    # Initialize and run the simplified AI dashboard
    dashboard = SimpleAIDashboard()
    dashboard.run()
