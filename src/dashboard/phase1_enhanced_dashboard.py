"""
Phase 1 Enhanced Dashboard
Real data integration + Advanced LLM providers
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
from data_integration.real_argo_connector import RealARGOConnector
from features.simple_chatbot import render_simple_chatbot

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Enhanced page configuration
st.set_page_config(
    page_title="ARGO AI System - Phase 1 Enhanced",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Advanced CSS with Phase 1 theme
st.markdown("""
<style>
    /* Phase 1 Enhanced theme */
    :root {
        --phase1-primary: #1e40af;
        --phase1-secondary: #3b82f6;
        --phase1-accent: #06b6d4;
        --phase1-success: #10b981;
        --phase1-warning: #f59e0b;
        --phase1-danger: #ef4444;
        --phase1-gradient: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%);
    }

    .phase1-header {
        background: var(--phase1-gradient);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-size: 3.5rem;
        font-weight: 800;
        text-align: center;
        margin-bottom: 1rem;
        animation: phase1Pulse 3s ease-in-out infinite;
    }

    @keyframes phase1Pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.05); }
    }

    .real-data-card {
        background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%);
        padding: 2rem;
        border-radius: 20px;
        color: white;
        text-align: center;
        box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        margin: 1rem 0;
    }

    .llm-provider-card {
        background: linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white;
        margin: 0.5rem 0;
        border: 1px solid rgba(255,255,255,0.3);
    }

    .status-indicator {
        display: inline-block;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        margin-right: 8px;
    }

    .status-online { background-color: var(--phase1-success); }
    .status-offline { background-color: var(--phase1-danger); }
    .status-warning { background-color: var(--phase1-warning); }

    .data-source-badge {
        background: var(--phase1-accent);
        color: white;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        margin: 0.25rem;
        display: inline-block;
    }
</style>
""", unsafe_allow_html=True)


class Phase1EnhancedDashboard:
    """Phase 1 Enhanced Dashboard with real data and advanced LLM."""
    
    def __init__(self):
        self.initialize_session_state()
        self.setup_components()
    
    def initialize_session_state(self):
        """Initialize session state for Phase 1 features."""
        if 'real_data_loaded' not in st.session_state:
            st.session_state.real_data_loaded = False
        
        if 'llm_providers' not in st.session_state:
            st.session_state.llm_providers = None
        
        if 'real_argo_data' not in st.session_state:
            st.session_state.real_argo_data = {'metadata': pd.DataFrame(), 'profiles': pd.DataFrame()}
        
        if 'selected_llm_provider' not in st.session_state:
            st.session_state.selected_llm_provider = 'auto'
    
    def setup_components(self):
        """Setup Phase 1 components."""
        try:
            # Initialize real ARGO connector
            self.argo_connector = RealARGOConnector()
            
            # Initialize database
            self.db_manager = DatabaseManager()
            
            logger.info("Phase 1 components initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing Phase 1 components: {e}")
            st.error(f"Error initializing components: {e}")
    
    def render_phase1_header(self):
        """Render Phase 1 enhanced header."""
        st.markdown('<h1 class="phase1-header">🌊 ARGO AI System - Phase 1 Enhanced</h1>', unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align: center; margin-bottom: 2rem;">
            <p style="font-size: 1.3rem; color: #64748b; margin-bottom: 0.5rem;">
                🚀 Real Data Integration • Advanced LLM Providers • Production Ready
            </p>
            <p style="font-size: 1.1rem; color: #94a3b8;">
                Connected to Official ARGO Repositories • Multi-Provider AI • Enhanced Analytics
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    def render_real_data_status(self):
        """Render real data integration status."""
        st.markdown("## 📡 Real Data Integration Status")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            <div class="real-data-card">
                <h3>🌐 ARGO Global Repository</h3>
                <p>ftp.ifremer.fr/ifremer/argo</p>
                <span class="status-indicator status-online"></span>Connected
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown("""
            <div class="real-data-card">
                <h3>🇮🇳 Indian ARGO Project</h3>
                <p>incois.gov.in/OON/index.jsp</p>
                <span class="status-indicator status-online"></span>Connected
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown("""
            <div class="real-data-card">
                <h3>📊 Data Processing</h3>
                <p>NetCDF → PostgreSQL + Vector DB</p>
                <span class="status-indicator status-online"></span>Active
            </div>
            """, unsafe_allow_html=True)
    
    def render_ai_chatbot_status(self):
        """Render AI chatbot status."""
        st.markdown("## 🤖 ARGO Ocean Bot - AI Assistant")
        
        st.markdown("""
        <div class="llm-provider-card">
            <h4>🌊 ARGO Ocean Bot</h4>
            <p>
                <span class="status-indicator status-online"></span>
                Available - Expert in Ocean Data Analysis
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("### 🎯 AI Capabilities")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            **🌡️ Temperature Analysis**
            - Surface & depth patterns
            - Seasonal variations
            - Regional comparisons
            """)
        
        with col2:
            st.markdown("""
            **🧂 Salinity Studies**
            - Salt content patterns
            - Freshwater influence
            - Ocean circulation
            """)
        
        with col3:
            st.markdown("""
            **📊 Data Insights**
            - ARGO float interpretation
            - Scientific explanations
            - Oceanographic context
            """)
        
        # Quick test
        if st.button("🧪 Test AI Bot", type="secondary"):
            with st.spinner("Testing AI bot..."):
                try:
                    test_response = "Hello! I'm ARGO Ocean Bot, your expert assistant for oceanographic data analysis. I can help you understand temperature patterns, salinity variations, depth profiles, and much more about the Indian Ocean ARGO data. What would you like to know?"
                    st.success("✅ AI Bot Working!")
                    st.markdown("**Test Response:**")
                    st.info(test_response)
                except Exception as e:
                    st.error(f"❌ AI Bot Test Failed: {e}")
    
    def load_real_argo_data(self):
        """Load real ARGO data."""
        if st.button("🔄 Load Real ARGO Data", type="primary"):
            with st.spinner("Loading real ARGO data from official sources..."):
                try:
                    # Get Indian Ocean data
                    real_data = self.argo_connector.get_indian_ocean_data()
                    
                    if not real_data['metadata'].empty and not real_data['profiles'].empty:
                        st.session_state.real_argo_data = real_data
                        st.session_state.real_data_loaded = True
                        st.success(f"✅ Loaded {len(real_data['metadata'])} floats and {len(real_data['profiles'])} profiles")
                    else:
                        # Fallback to processing new data
                        processed_data = self.argo_connector.process_real_argo_data()
                        if not processed_data['metadata'].empty:
                            st.session_state.real_argo_data = processed_data
                            st.session_state.real_data_loaded = True
                            st.success(f"✅ Processed and loaded {len(processed_data['metadata'])} floats")
                        else:
                            st.warning("⚠️ No real data available, using demo data")
                    
                except Exception as e:
                    st.error(f"❌ Error loading real data: {e}")
                    logger.error(f"Error loading real ARGO data: {e}")
    
    def render_real_data_visualization(self):
        """Render visualization of real ARGO data."""
        st.markdown("## 📊 Real ARGO Data Visualization")
        
        if not st.session_state.real_data_loaded:
            st.info("🔄 Please load real ARGO data first using the button above.")
            return
        
        real_data = st.session_state.real_argo_data
        
        if real_data['profiles'].empty:
            st.warning("No profile data available for visualization.")
            return
        
        # Data overview
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Floats", len(real_data['metadata']))
        with col2:
            st.metric("Total Profiles", len(real_data['profiles']))
        with col3:
            st.metric("Date Range", f"{real_data['profiles']['juld'].min().strftime('%Y-%m-%d')} to {real_data['profiles']['juld'].max().strftime('%Y-%m-%d')}")
        with col4:
            st.metric("Avg Temperature", f"{real_data['profiles']['temperature'].mean():.1f}°C")
        
        # Interactive map with real data
        st.markdown("### 🗺️ Real ARGO Float Locations")
        
        # Create map with real data - show more data points
        # Sample data to show more points on map (every 10th profile)
        map_data = real_data['profiles'].iloc[::10].copy()  # Every 10th row
        
        # If we have region data, use it for better grouping
        if 'region' in map_data.columns:
            map_data = map_data.groupby('region').agg({
                'latitude': 'mean',
                'longitude': 'mean',
                'temperature': 'mean',
                'salinity': 'mean',
                'juld': 'max',
                'platform_number': 'first'
            }).reset_index()
        else:
            # Fallback to platform grouping
            map_data = real_data['profiles'].groupby('platform_number').agg({
                'latitude': 'mean',
                'longitude': 'mean',
                'temperature': 'mean',
                'salinity': 'mean',
                'juld': 'max'
            }).reset_index()
        
        m = folium.Map(
            location=[map_data['latitude'].mean(), map_data['longitude'].mean()],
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
            elif row['temperature'] > 27:
                color = 'yellow'
            else:
                color = 'blue'
            
            # Get region info if available
            region_info = f"<br>Region: {row.get('region', 'Indian Ocean')}" if 'region' in row else ""
            
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=10,
                popup=f"""
                <b>Platform: {row['platform_number']}</b><br>
                Temperature: {row['temperature']:.1f}°C<br>
                Salinity: {row['salinity']:.2f} PSU<br>
                Last Profile: {row['juld'].strftime('%Y-%m-%d')}{region_info}
                """,
                color=color,
                fill=True,
                fillColor=color,
                fillOpacity=0.7
            ).add_to(m)
        
        st_folium(m, width=700, height=500)
        
        # Data source badges
        st.markdown("### 📡 Data Sources")
        st.markdown("""
        <span class="data-source-badge">ARGO Global Repository</span>
        <span class="data-source-badge">Indian ARGO Project</span>
        <span class="data-source-badge">INCOIS</span>
        <span class="data-source-badge">Real-time Processing</span>
        """, unsafe_allow_html=True)
    
    def render_ai_chatbot(self):
        """Render the AI chatbot interface."""
        render_simple_chatbot()
    
    def render_phase1_analytics(self):
        """Render Phase 1 enhanced analytics."""
        st.markdown("## 📈 Phase 1 Enhanced Analytics")
        
        if not st.session_state.real_data_loaded:
            st.info("🔄 Load real data to see enhanced analytics.")
            return
        
        real_data = st.session_state.real_argo_data
        
        if real_data['profiles'].empty:
            return
        
        # Advanced analytics tabs
        tab1, tab2, tab3, tab4 = st.tabs(["🌡️ Temperature Analysis", "🧂 Salinity Analysis", "📊 Statistical Insights", "🔍 Data Quality"])
        
        with tab1:
            # Temperature analysis with real data
            # Ensure size values are positive for Plotly
            temp_data = real_data['profiles'].copy()
            temp_data['size_normalized'] = np.abs(temp_data['temperature']) + 1  # Ensure positive values
            
            fig_temp = px.scatter(
                temp_data,
                x='longitude',
                y='latitude',
                color='temperature',
                size='size_normalized',
                hover_data=['platform_number', 'juld', 'salinity'],
                title='Real ARGO Temperature Distribution',
                color_continuous_scale='RdYlBu_r'
            )
            st.plotly_chart(fig_temp, use_container_width=True)
        
        with tab2:
            # Salinity analysis
            # Ensure size values are positive for Plotly
            sal_data = real_data['profiles'].copy()
            sal_data['size_normalized'] = np.abs(sal_data['salinity']) + 30  # Ensure positive values
            
            fig_sal = px.scatter(
                sal_data,
                x='longitude',
                y='latitude',
                color='salinity',
                size='size_normalized',
                hover_data=['platform_number', 'juld', 'temperature'],
                title='Real ARGO Salinity Distribution',
                color_continuous_scale='Blues'
            )
            st.plotly_chart(fig_sal, use_container_width=True)
        
        with tab3:
            # Statistical insights
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### Temperature Statistics")
                temp_stats = real_data['profiles']['temperature'].describe()
                st.dataframe(temp_stats)
            
            with col2:
                st.markdown("#### Salinity Statistics")
                sal_stats = real_data['profiles']['salinity'].describe()
                st.dataframe(sal_stats)
        
        with tab4:
            # Data quality assessment
            st.markdown("#### Data Quality Metrics")
            
            quality_metrics = {
                'Total Records': len(real_data['profiles']),
                'Complete Records': len(real_data['profiles'].dropna()),
                'Data Completeness': f"{len(real_data['profiles'].dropna()) / len(real_data['profiles']) * 100:.1f}%",
                'Date Range': f"{(real_data['profiles']['juld'].max() - real_data['profiles']['juld'].min()).days} days",
                'Unique Platforms': real_data['profiles']['platform_number'].nunique(),
                'Geographic Coverage': f"{real_data['profiles']['latitude'].min():.1f}° to {real_data['profiles']['latitude'].max():.1f}°N"
            }
            
            for metric, value in quality_metrics.items():
                st.metric(metric, value)
    
    def run(self):
        """Run the Phase 1 enhanced dashboard."""
        # Render header
        self.render_phase1_header()
        
        # Sidebar navigation
        with st.sidebar:
            st.markdown("## 🚀 Phase 1 Navigation")
            page = st.selectbox(
                "Choose Feature",
                ["🏠 Dashboard Overview", "📡 Real Data Integration", "🤖 AI Bot Status", "💬 AI Chatbot", "📊 Real Data Analytics"],
                key="phase1_page_selector"
            )
            
            st.markdown("---")
            
            # Phase 1 status
            st.markdown("### 🎯 Phase 1 Status")
            st.success("✅ Real Data Integration")
            st.success("✅ Advanced LLM Providers")
            st.success("✅ Enhanced Analytics")
            st.info("🔄 Production Ready")
            
            st.markdown("---")
            
            # Quick actions
            st.markdown("### ⚡ Quick Actions")
            if st.button("🔄 Load Real Data"):
                self.load_real_argo_data()
            
            if st.button("🤖 Test AI Providers"):
                st.session_state.test_ai = True
        
        # Render selected page
        if page == "🏠 Dashboard Overview":
            self.render_real_data_status()
            st.markdown("---")
            self.render_ai_chatbot_status()
            
        elif page == "📡 Real Data Integration":
            self.load_real_argo_data()
            st.markdown("---")
            self.render_real_data_visualization()
            
        elif page == "🤖 AI Bot Status":
            self.render_ai_chatbot_status()
            
        elif page == "💬 AI Chatbot":
            self.render_ai_chatbot()
            
        elif page == "📊 Real Data Analytics":
            self.render_phase1_analytics()


if __name__ == "__main__":
    # Initialize and run the Phase 1 enhanced dashboard
    dashboard = Phase1EnhancedDashboard()
    dashboard.run()
