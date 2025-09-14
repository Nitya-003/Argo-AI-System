"""
Geospatial Explorer: Interactive Maps with Profile Plots

This module provides an interactive geospatial explorer for ARGO float data
with maps, tracks, profile pins, and clickable profile visualizations.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import st_folium
from typing import Dict, List, Optional, Tuple, Any
import json
from datetime import datetime, timedelta
import os
import sys

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from database.models import DatabaseManager


class GeospatialExplorer:
    """Interactive geospatial explorer for ARGO data."""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        
        # Color schemes for different parameters
        self.param_colors = {
            'temperature': 'Reds',
            'salinity': 'Blues',
            'oxygen': 'Greens',
            'chlorophyll': 'Viridis',
            'pressure': 'Oranges',
            'density': 'Purples'
        }
    
    def get_float_locations(self, region: str = 'Indian Ocean', 
                          time_range: Optional[Tuple[datetime, datetime]] = None) -> pd.DataFrame:
        """Get ARGO float locations for mapping."""
        
        try:
            session = self.db_manager.get_session()
            
            # Base query for float locations
            query = """
            SELECT DISTINCT 
                platform_number,
                latitude,
                longitude,
                date,
                ocean,
                institution,
                profiler_type
            FROM argo_floats 
            WHERE ocean = :ocean
            """
            
            params = {'ocean': region}
            
            # Add time constraints if provided
            if time_range:
                start_date, end_date = time_range
                query += " AND date BETWEEN :start_date AND :end_date"
                params['start_date'] = start_date
                params['end_date'] = end_date
            
            query += " ORDER BY date DESC"
            
            result = session.execute(query, params)
            data = pd.DataFrame(result.fetchall(), columns=result.keys())
            session.close()
            
            return data
            
        except Exception as e:
            st.error(f"Error fetching float locations: {e}")
            return pd.DataFrame()
    
    def get_float_tracks(self, platform_number: str, 
                        days_back: int = 30) -> pd.DataFrame:
        """Get track data for a specific float."""
        
        try:
            session = self.db_manager.get_session()
            
            query = """
            SELECT 
                latitude,
                longitude,
                date,
                pressure,
                temperature,
                salinity
            FROM argo_profiles 
            WHERE platform_number = :platform 
            AND date >= :start_date
            ORDER BY date ASC
            """
            
            start_date = datetime.now() - timedelta(days=days_back)
            
            result = session.execute(query, {
                'platform': platform_number,
                'start_date': start_date
            })
            
            data = pd.DataFrame(result.fetchall(), columns=result.keys())
            session.close()
            
            return data
            
        except Exception as e:
            st.error(f"Error fetching float track: {e}")
            return pd.DataFrame()
    
    def get_profile_data(self, platform_number: str, 
                        profile_date: Optional[datetime] = None) -> pd.DataFrame:
        """Get profile data for a specific float and date."""
        
        try:
            session = self.db_manager.get_session()
            
            query = """
            SELECT 
                pressure,
                temperature,
                salinity,
                oxygen,
                chlorophyll,
                density
            FROM argo_profiles 
            WHERE platform_number = :platform
            """
            
            params = {'platform': platform_number}
            
            if profile_date:
                query += " AND DATE(date) = :profile_date"
                params['profile_date'] = profile_date.date()
            
            query += " ORDER BY pressure ASC"
            
            result = session.execute(query, params)
            data = pd.DataFrame(result.fetchall(), columns=result.keys())
            session.close()
            
            return data
            
        except Exception as e:
            st.error(f"Error fetching profile data: {e}")
            return pd.DataFrame()
    
    def create_interactive_map(self, float_data: pd.DataFrame, 
                             selected_platform: Optional[str] = None) -> folium.Map:
        """Create interactive Folium map with ARGO floats."""
        
        if float_data.empty:
            return folium.Map(location=[15, 75], zoom_start=4)
        
        # Calculate map center
        center_lat = float_data['latitude'].mean()
        center_lon = float_data['longitude'].mean()
        
        # Create map
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=6,
            tiles='OpenStreetMap'
        )
        
        # Add float markers
        for _, row in float_data.iterrows():
            # Determine marker color based on selection
            if selected_platform and row['platform_number'] == selected_platform:
                color = 'red'
                size = 15
            else:
                color = 'blue'
                size = 10
            
            # Create popup text
            popup_text = f"""
            <b>Platform:</b> {row['platform_number']}<br>
            <b>Location:</b> {row['latitude']:.3f}°N, {row['longitude']:.3f}°E<br>
            <b>Date:</b> {row['date']}<br>
            <b>Ocean:</b> {row['ocean']}<br>
            <b>Institution:</b> {row['institution']}<br>
            <b>Type:</b> {row['profiler_type']}<br>
            <button onclick="selectFloat('{row['platform_number']}')">View Profile</button>
            """
            
            # Add marker
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=size,
                popup=folium.Popup(popup_text, max_width=300),
                color='black',
                fillColor=color,
                fillOpacity=0.7,
                weight=2
            ).add_to(m)
        
        return m
    
    def create_track_map(self, track_data: pd.DataFrame, 
                        platform_number: str) -> folium.Map:
        """Create map showing float track."""
        
        if track_data.empty:
            return folium.Map(location=[15, 75], zoom_start=4)
        
        # Calculate map center
        center_lat = track_data['latitude'].mean()
        center_lon = track_data['longitude'].mean()
        
        # Create map
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=8,
            tiles='OpenStreetMap'
        )
        
        # Add track line
        if len(track_data) > 1:
            folium.PolyLine(
                locations=list(zip(track_data['latitude'], track_data['longitude'])),
                color='blue',
                weight=3,
                opacity=0.7
            ).add_to(m)
        
        # Add start and end markers
        if len(track_data) > 0:
            # Start marker
            folium.CircleMarker(
                location=[track_data.iloc[0]['latitude'], track_data.iloc[0]['longitude']],
                radius=8,
                popup=f"Start: {track_data.iloc[0]['date']}",
                color='green',
                fillColor='green',
                fillOpacity=0.8
            ).add_to(m)
            
            # End marker
            folium.CircleMarker(
                location=[track_data.iloc[-1]['latitude'], track_data.iloc[-1]['longitude']],
                radius=8,
                popup=f"End: {track_data.iloc[-1]['date']}",
                color='red',
                fillColor='red',
                fillOpacity=0.8
            ).add_to(m)
        
        return m
    
    def create_profile_plots(self, profile_data: pd.DataFrame, 
                           platform_number: str) -> Dict[str, go.Figure]:
        """Create T/S, O2, and Chl-a profile plots."""
        
        plots = {}
        
        if profile_data.empty:
            return plots
        
        # Temperature-Salinity plot
        if 'temperature' in profile_data.columns and 'salinity' in profile_data.columns:
            fig_ts = go.Figure()
            fig_ts.add_trace(go.Scatter(
                x=profile_data['salinity'],
                y=profile_data['temperature'],
                mode='markers+lines',
                marker=dict(
                    size=6,
                    color=profile_data['pressure'],
                    colorscale='Viridis',
                    colorbar=dict(title="Pressure (dbar)"),
                    showscale=True
                ),
                line=dict(width=2, color='blue'),
                name='T-S Profile'
            ))
            
            fig_ts.update_layout(
                title=f"Temperature-Salinity Diagram - Platform {platform_number}",
                xaxis_title="Salinity (PSU)",
                yaxis_title="Temperature (°C)",
                height=500
            )
            
            plots['ts'] = fig_ts
        
        # Oxygen profile
        if 'oxygen' in profile_data.columns:
            fig_o2 = go.Figure()
            fig_o2.add_trace(go.Scatter(
                x=profile_data['oxygen'],
                y=-profile_data['pressure'],  # Negative for depth
                mode='lines+markers',
                line=dict(width=3, color='green'),
                marker=dict(size=6, color='green'),
                name='Oxygen Profile'
            ))
            
            fig_o2.update_layout(
                title=f"Oxygen Profile - Platform {platform_number}",
                xaxis_title="Oxygen (μmol/kg)",
                yaxis_title="Depth (m)",
                yaxis=dict(autorange='reversed'),
                height=500
            )
            
            plots['oxygen'] = fig_o2
        
        # Chlorophyll profile
        if 'chlorophyll' in profile_data.columns:
            fig_chl = go.Figure()
            fig_chl.add_trace(go.Scatter(
                x=profile_data['chlorophyll'],
                y=-profile_data['pressure'],  # Negative for depth
                mode='lines+markers',
                line=dict(width=3, color='orange'),
                marker=dict(size=6, color='orange'),
                name='Chlorophyll Profile'
            ))
            
            fig_chl.update_layout(
                title=f"Chlorophyll Profile - Platform {platform_number}",
                xaxis_title="Chlorophyll-a (mg/m³)",
                yaxis_title="Depth (m)",
                yaxis=dict(autorange='reversed'),
                height=500
            )
            
            plots['chlorophyll'] = fig_chl
        
        # Depth-time section
        if 'temperature' in profile_data.columns:
            fig_dt = go.Figure()
            fig_dt.add_trace(go.Scatter(
                x=profile_data['temperature'],
                y=-profile_data['pressure'],  # Negative for depth
                mode='lines+markers',
                line=dict(width=3, color='red'),
                marker=dict(size=6, color='red'),
                name='Temperature Profile'
            ))
            
            fig_dt.update_layout(
                title=f"Temperature Profile - Platform {platform_number}",
                xaxis_title="Temperature (°C)",
                yaxis_title="Depth (m)",
                yaxis=dict(autorange='reversed'),
                height=500
            )
            
            plots['temperature'] = fig_dt
        
        return plots
    
    def create_depth_time_section(self, profile_data: pd.DataFrame, 
                                 platform_number: str) -> go.Figure:
        """Create depth-time section visualization."""
        
        if profile_data.empty or 'temperature' not in profile_data.columns:
            return go.Figure()
        
        # Create contour plot for depth-time section
        fig = go.Figure(data=go.Contour(
            x=profile_data['pressure'],  # Time axis (simplified)
            y=-profile_data['pressure'],  # Depth axis
            z=profile_data['temperature'],  # Temperature values
            colorscale='Viridis',
            colorbar=dict(title="Temperature (°C)"),
            contours=dict(
                showlines=True,
                labelfont=dict(size=12, color="white")
            )
        ))
        
        fig.update_layout(
            title=f"Depth-Time Section - Platform {platform_number}",
            xaxis_title="Pressure (dbar)",
            yaxis_title="Depth (m)",
            height=500
        )
        
        return fig


def render_geospatial_explorer():
    """Render the Geospatial Explorer interface in Streamlit."""
    
    st.markdown("## 🗺️ Geospatial Explorer: Interactive ARGO Float Maps")
    
    # Initialize explorer
    if 'geospatial_explorer' not in st.session_state:
        st.session_state.geospatial_explorer = GeospatialExplorer()
    
    explorer = st.session_state.geospatial_explorer
    
    # Sidebar controls
    st.sidebar.markdown("### 🎛️ Map Controls")
    
    # Region selection
    region = st.sidebar.selectbox(
        "Select Ocean Region:",
        ["Indian Ocean", "Arabian Sea", "Bay of Bengal", "Global"]
    )
    
    # Time range selection
    time_range = st.sidebar.selectbox(
        "Select Time Range:",
        ["Last 7 days", "Last 30 days", "Last 3 months", "Last year", "All time"]
    )
    
    # Convert time range to datetime
    if time_range == "Last 7 days":
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
    elif time_range == "Last 30 days":
        start_date = datetime.now() - timedelta(days=30)
        end_date = datetime.now()
    elif time_range == "Last 3 months":
        start_date = datetime.now() - timedelta(days=90)
        end_date = datetime.now()
    elif time_range == "Last year":
        start_date = datetime.now() - timedelta(days=365)
        end_date = datetime.now()
    else:
        start_date = None
        end_date = None
    
    # Load float data
    with st.spinner("Loading ARGO float locations..."):
        float_data = explorer.get_float_locations(
            region=region,
            time_range=(start_date, end_date) if start_date else None
        )
    
    if not float_data.empty:
        st.success(f"✅ Loaded {len(float_data)} ARGO float locations")
        
        # Float selection
        st.markdown("### 🎯 Select ARGO Float")
        
        # Create float selection
        float_options = [f"{row['platform_number']} - {row['date']}" 
                        for _, row in float_data.iterrows()]
        
        selected_float_info = st.selectbox(
            "Choose a float to explore:",
            float_options
        )
        
        if selected_float_info:
            selected_platform = selected_float_info.split(' - ')[0]
            
            # Create interactive map
            st.markdown("### 🗺️ Interactive Map")
            
            # Create map with selected float highlighted
            m = explorer.create_interactive_map(float_data, selected_platform)
            
            # Display map
            map_data = st_folium(m, width=700, height=500)
            
            # Float details and profile plots
            if selected_platform:
                st.markdown(f"### 📊 Profile Analysis - Platform {selected_platform}")
                
                # Get profile data
                with st.spinner("Loading profile data..."):
                    profile_data = explorer.get_profile_data(selected_platform)
                
                if not profile_data.empty:
                    # Create profile plots
                    plots = explorer.create_profile_plots(profile_data, selected_platform)
                    
                    # Display plots
                    if plots:
                        # T-S diagram
                        if 'ts' in plots:
                            st.plotly_chart(plots['ts'], use_container_width=True)
                        
                        # Oxygen profile
                        if 'oxygen' in plots:
                            st.plotly_chart(plots['oxygen'], use_container_width=True)
                        
                        # Chlorophyll profile
                        if 'chlorophyll' in plots:
                            st.plotly_chart(plots['chlorophyll'], use_container_width=True)
                        
                        # Temperature profile
                        if 'temperature' in plots:
                            st.plotly_chart(plots['temperature'], use_container_width=True)
                    
                    # Depth-time section
                    st.markdown("### ⏰ Depth-Time Section")
                    dt_section = explorer.create_depth_time_section(profile_data, selected_platform)
                    st.plotly_chart(dt_section, use_container_width=True)
                
                # Float track
                st.markdown("### 🛤️ Float Track (Last 30 Days)")
                
                with st.spinner("Loading float track..."):
                    track_data = explorer.get_float_tracks(selected_platform, days_back=30)
                
                if not track_data.empty:
                    # Create track map
                    track_map = explorer.create_track_map(track_data, selected_platform)
                    st_folium(track_map, width=700, height=400)
                    
                    # Track statistics
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Track Points", len(track_data))
                    with col2:
                        st.metric("Latitude Range", f"{track_data['latitude'].min():.2f}° - {track_data['latitude'].max():.2f}°")
                    with col3:
                        st.metric("Longitude Range", f"{track_data['longitude'].min():.2f}° - {track_data['longitude'].max():.2f}°")
                    with col4:
                        st.metric("Date Range", f"{track_data['date'].min().strftime('%Y-%m-%d')} - {track_data['date'].max().strftime('%Y-%m-%d')}")
                
                else:
                    st.warning("No track data available for this float.")
        
        # Summary statistics
        st.markdown("### 📈 Region Summary")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Floats", len(float_data))
        with col2:
            st.metric("Unique Platforms", float_data['platform_number'].nunique())
        with col3:
            st.metric("Latitude Range", f"{float_data['latitude'].min():.1f}° - {float_data['latitude'].max():.1f}°")
        with col4:
            st.metric("Longitude Range", f"{float_data['longitude'].min():.1f}° - {float_data['longitude'].max():.1f}°")
        
        # Institution breakdown
        st.markdown("### 🏛️ Data Sources")
        institution_counts = float_data['institution'].value_counts()
        st.bar_chart(institution_counts)
    
    else:
        st.warning("No ARGO float data found for the selected criteria.")


if __name__ == "__main__":
    render_geospatial_explorer()
