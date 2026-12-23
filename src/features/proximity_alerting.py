"""
Proximity Search & Alerting: Nearest ARGO Floats with ETA Calculations

This module provides proximity search functionality to find nearest ARGO floats
to specific locations with ETA calculations based on drift speeds.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, List, Optional, Tuple, Any
import json
from datetime import datetime, timedelta
import os
import sys
from geopy.distance import geodesic
import folium
from streamlit_folium import st_folium

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from database.models import DatabaseManager


class ProximityAlertingSystem:
    """Proximity search and alerting system for ARGO floats."""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        
        # Major coastal cities in India
        self.coastal_cities = {
            'Kochi': {'lat': 9.9312, 'lon': 76.2673, 'state': 'Kerala'},
            'Mumbai': {'lat': 19.0760, 'lon': 72.8777, 'state': 'Maharashtra'},
            'Chennai': {'lat': 13.0827, 'lon': 80.2707, 'state': 'Tamil Nadu'},
            'Kolkata': {'lat': 22.5726, 'lon': 88.3639, 'state': 'West Bengal'},
            'Visakhapatnam': {'lat': 17.6868, 'lon': 83.2185, 'state': 'Andhra Pradesh'},
            'Goa': {'lat': 15.2993, 'lon': 74.1240, 'state': 'Goa'},
            'Puducherry': {'lat': 11.9416, 'lon': 79.8083, 'state': 'Puducherry'},
            'Kochi Port': {'lat': 9.9667, 'lon': 76.2333, 'state': 'Kerala'},
            'Mumbai Port': {'lat': 18.9333, 'lon': 72.8333, 'state': 'Maharashtra'},
            'Chennai Port': {'lat': 13.0833, 'lon': 80.2833, 'state': 'Tamil Nadu'}
        }
        
        # Alert thresholds
        self.alert_thresholds = {
            'critical': 50,    # km
            'warning': 100,    # km
            'info': 200       # km
        }
    
    def get_active_floats(self, region: str = 'Indian Ocean', 
                         days_back: int = 7) -> pd.DataFrame:
        """Get active ARGO floats with recent data."""
        
        try:
            session = self.db_manager.get_session()
            
            # Get floats with recent data
            query = """
            SELECT DISTINCT 
                platform_number,
                latitude,
                longitude,
                date,
                ocean,
                institution,
                profiler_type,
                data_center
            FROM argo_floats 
            WHERE ocean = :ocean
            AND date >= :start_date
            ORDER BY date DESC
            """
            
            start_date = datetime.now() - timedelta(days=days_back)
            
            result = session.execute(query, {
                'ocean': region,
                'start_date': start_date
            })
            
            data = pd.DataFrame(result.fetchall(), columns=result.keys())
            session.close()
            
            return data
            
        except Exception as e:
            st.error(f"Error fetching active floats: {e}")
            return pd.DataFrame()
    
    def calculate_distances(self, target_lat: float, target_lon: float, 
                          float_data: pd.DataFrame) -> pd.DataFrame:
        """Calculate distances from target location to all floats."""
        
        if float_data.empty:
            return pd.DataFrame()
        
        # Calculate distances using geodesic distance
        distances = []
        
        for _, row in float_data.iterrows():
            try:
                distance = geodesic(
                    (target_lat, target_lon),
                    (row['latitude'], row['longitude'])
                ).kilometers
                
                distances.append({
                    'platform_number': row['platform_number'],
                    'latitude': row['latitude'],
                    'longitude': row['longitude'],
                    'date': row['date'],
                    'ocean': row['ocean'],
                    'institution': row['institution'],
                    'profiler_type': row['profiler_type'],
                    'data_center': row['data_center'],
                    'distance_km': distance,
                    'distance_nm': distance * 0.539957  # Convert to nautical miles
                })
            except Exception as e:
                st.warning(f"Error calculating distance for platform {row['platform_number']}: {e}")
                continue
        
        return pd.DataFrame(distances)
    
    def get_float_drift_speed(self, platform_number: str, 
                            days_back: int = 30) -> float:
        """Calculate drift speed for a float based on recent positions."""
        
        try:
            session = self.db_manager.get_session()
            
            # Get recent positions
            query = """
            SELECT 
                latitude,
                longitude,
                date
            FROM argo_floats 
            WHERE platform_number = :platform
            AND date >= :start_date
            ORDER BY date ASC
            """
            
            start_date = datetime.now() - timedelta(days=days_back)
            
            result = session.execute(query, {
                'platform': platform_number,
                'start_date': start_date
            })
            
            positions = pd.DataFrame(result.fetchall(), columns=result.keys())
            session.close()
            
            if len(positions) < 2:
                return 0.0  # No movement data
            
            # Calculate total distance and time
            total_distance = 0.0
            total_time = 0.0
            
            for i in range(1, len(positions)):
                prev_pos = positions.iloc[i-1]
                curr_pos = positions.iloc[i]
                
                # Calculate distance
                distance = geodesic(
                    (prev_pos['latitude'], prev_pos['longitude']),
                    (curr_pos['latitude'], curr_pos['longitude'])
                ).kilometers
                
                # Calculate time difference in hours
                time_diff = (curr_pos['date'] - prev_pos['date']).total_seconds() / 3600
                
                total_distance += distance
                total_time += time_diff
            
            if total_time > 0:
                return total_distance / total_time  # km/h
            else:
                return 0.0
                
        except Exception as e:
            st.warning(f"Error calculating drift speed for {platform_number}: {e}")
            return 0.0
    
    def calculate_eta(self, distance_km: float, drift_speed_kmh: float) -> Dict[str, Any]:
        """Calculate ETA based on distance and drift speed."""
        
        if drift_speed_kmh <= 0:
            return {
                'eta_hours': None,
                'eta_days': None,
                'eta_estimate': 'Unknown (no drift data)',
                'drift_speed': 0.0
            }
        
        eta_hours = distance_km / drift_speed_kmh
        eta_days = eta_hours / 24
        
        if eta_days < 1:
            eta_estimate = f"{eta_hours:.1f} hours"
        elif eta_days < 7:
            eta_estimate = f"{eta_days:.1f} days"
        else:
            eta_estimate = f"{eta_days/7:.1f} weeks"
        
        return {
            'eta_hours': eta_hours,
            'eta_days': eta_days,
            'eta_estimate': eta_estimate,
            'drift_speed': drift_speed_kmh
        }
    
    def find_nearest_floats(self, target_lat: float, target_lon: float, 
                          max_floats: int = 10, max_distance: float = 500) -> pd.DataFrame:
        """Find nearest ARGO floats to target location."""
        
        # Get active floats
        active_floats = self.get_active_floats()
        
        if active_floats.empty:
            return pd.DataFrame()
        
        # Calculate distances
        float_distances = self.calculate_distances(target_lat, target_lon, active_floats)
        
        if float_distances.empty:
            return pd.DataFrame()
        
        # Filter by maximum distance
        float_distances = float_distances[float_distances['distance_km'] <= max_distance]
        
        # Sort by distance
        float_distances = float_distances.sort_values('distance_km').head(max_floats)
        
        # Calculate drift speeds and ETAs
        etas = []
        drift_speeds = []
        
        for _, row in float_distances.iterrows():
            drift_speed = self.get_float_drift_speed(row['platform_number'])
            eta_info = self.calculate_eta(row['distance_km'], drift_speed)
            
            etas.append(eta_info['eta_estimate'])
            drift_speeds.append(drift_speed)
        
        float_distances['eta'] = etas
        float_distances['drift_speed_kmh'] = drift_speeds
        
        return float_distances
    
    def create_proximity_map(self, target_lat: float, target_lon: float, 
                           nearest_floats: pd.DataFrame) -> folium.Map:
        """Create map showing target location and nearest floats."""
        
        # Create map centered on target
        m = folium.Map(
            location=[target_lat, target_lon],
            zoom_start=8,
            tiles='OpenStreetMap'
        )
        
        # Add target location marker
        folium.Marker(
            location=[target_lat, target_lon],
            popup=f"Target Location<br>Lat: {target_lat:.4f}°N<br>Lon: {target_lon:.4f}°E",
            icon=folium.Icon(color='red', icon='star', prefix='fa')
        ).add_to(m)
        
        # Add float markers
        for _, row in nearest_floats.iterrows():
            # Determine marker color based on distance
            if row['distance_km'] <= self.alert_thresholds['critical']:
                color = 'red'
                icon = 'exclamation-triangle'
            elif row['distance_km'] <= self.alert_thresholds['warning']:
                color = 'orange'
                icon = 'warning'
            else:
                color = 'blue'
                icon = 'info-circle'
            
            # Create popup text
            popup_text = f"""
            <b>Platform:</b> {row['platform_number']}<br>
            <b>Distance:</b> {row['distance_km']:.1f} km ({row['distance_nm']:.1f} nm)<br>
            <b>ETA:</b> {row['eta']}<br>
            <b>Drift Speed:</b> {row['drift_speed_kmh']:.2f} km/h<br>
            <b>Institution:</b> {row['institution']}<br>
            <b>Last Update:</b> {row['date']}
            """
            
            folium.Marker(
                location=[row['latitude'], row['longitude']],
                popup=folium.Popup(popup_text, max_width=300),
                icon=folium.Icon(color=color, icon=icon, prefix='fa')
            ).add_to(m)
        
        # Add distance circles
        for threshold, radius in self.alert_thresholds.items():
            folium.Circle(
                location=[target_lat, target_lon],
                radius=radius * 1000,  # Convert km to meters
                popup=f"{threshold.title()} Zone: {radius} km",
                color='red' if threshold == 'critical' else 'orange' if threshold == 'warning' else 'blue',
                fill=False,
                weight=2
            ).add_to(m)
        
        return m
    
    def generate_alerts(self, nearest_floats: pd.DataFrame, 
                       target_location: str) -> Dict[str, List[Dict]]:
        """Generate alerts based on proximity and thresholds."""
        
        alerts = {
            'critical': [],
            'warning': [],
            'info': []
        }
        
        for _, row in nearest_floats.iterrows():
            alert_info = {
                'platform': row['platform_number'],
                'distance': row['distance_km'],
                'eta': row['eta'],
                'drift_speed': row['drift_speed_kmh'],
                'institution': row['institution'],
                'last_update': row['date']
            }
            
            if row['distance_km'] <= self.alert_thresholds['critical']:
                alerts['critical'].append(alert_info)
            elif row['distance_km'] <= self.alert_thresholds['warning']:
                alerts['warning'].append(alert_info)
            elif row['distance_km'] <= self.alert_thresholds['info']:
                alerts['info'].append(alert_info)
        
        return alerts


def render_proximity_alerting_interface():
    """Render the proximity alerting interface in Streamlit."""
    
    st.markdown("## 🎯 Proximity Search & Alerting: Nearest ARGO Floats")
    
    # Initialize system
    if 'proximity_system' not in st.session_state:
        st.session_state.proximity_system = ProximityAlertingSystem()
    
    system = st.session_state.proximity_system
    
    # Location selection
    st.markdown("### 📍 Target Location")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Custom coordinates or city selection
        location_type = st.radio(
            "Choose location input method:",
            ["Select from cities", "Enter custom coordinates"]
        )
        
        if location_type == "Select from cities":
            selected_city = st.selectbox(
                "Select coastal city:",
                list(system.coastal_cities.keys())
            )
            
            target_lat = system.coastal_cities[selected_city]['lat']
            target_lon = system.coastal_cities[selected_city]['lon']
            target_name = selected_city
            
        else:
            target_lat = st.number_input("Latitude (°N):", value=9.9312, format="%.4f")
            target_lon = st.number_input("Longitude (°E):", value=76.2673, format="%.4f")
            target_name = f"Custom Location ({target_lat:.4f}°N, {target_lon:.4f}°E)"
    
    with col2:
        # Search parameters
        max_floats = st.number_input("Maximum floats to find:", min_value=1, max_value=50, value=10)
        max_distance = st.number_input("Maximum distance (km):", min_value=10, max_value=1000, value=500)
    
    # Search button
    if st.button("🔍 Find Nearest ARGO Floats"):
        
        with st.spinner("Searching for nearest ARGO floats..."):
            
            # Find nearest floats
            nearest_floats = system.find_nearest_floats(
                target_lat=target_lat,
                target_lon=target_lon,
                max_floats=max_floats,
                max_distance=max_distance
            )
            
            if not nearest_floats.empty:
                st.success(f"✅ Found {len(nearest_floats)} ARGO floats near {target_name}")
                
                # Store results in session state
                st.session_state.nearest_floats = nearest_floats
                st.session_state.target_location = {
                    'lat': target_lat,
                    'lon': target_lon,
                    'name': target_name
                }
                
            else:
                st.warning(f"No ARGO floats found within {max_distance} km of {target_name}")
    
    # Display results if available
    if 'nearest_floats' in st.session_state and not st.session_state.nearest_floats.empty:
        
        nearest_floats = st.session_state.nearest_floats
        target_location = st.session_state.target_location
        
        # Generate alerts
        alerts = system.generate_alerts(nearest_floats, target_location['name'])
        
        # Display alerts
        st.markdown("### 🚨 Proximity Alerts")
        
        # Critical alerts
        if alerts['critical']:
            st.error(f"🚨 **CRITICAL ALERT**: {len(alerts['critical'])} float(s) within {system.alert_thresholds['critical']} km!")
            for alert in alerts['critical']:
                st.error(f"• **{alert['platform']}**: {alert['distance']:.1f} km away, ETA: {alert['eta']}")
        
        # Warning alerts
        if alerts['warning']:
            st.warning(f"⚠️ **WARNING**: {len(alerts['warning'])} float(s) within {system.alert_thresholds['warning']} km")
            for alert in alerts['warning']:
                st.warning(f"• **{alert['platform']}**: {alert['distance']:.1f} km away, ETA: {alert['eta']}")
        
        # Info alerts
        if alerts['info']:
            st.info(f"ℹ️ **INFO**: {len(alerts['info'])} float(s) within {system.alert_thresholds['info']} km")
            for alert in alerts['info']:
                st.info(f"• **{alert['platform']}**: {alert['distance']:.1f} km away, ETA: {alert['eta']}")
        
        # Interactive map
        st.markdown("### 🗺️ Proximity Map")
        
        proximity_map = system.create_proximity_map(
            target_location['lat'],
            target_location['lon'],
            nearest_floats
        )
        
        st_folium(proximity_map, width=700, height=500)
        
        # Results table
        st.markdown("### 📊 Nearest Floats Details")
        
        # Format table for display
        display_data = nearest_floats.copy()
        display_data['distance_km'] = display_data['distance_km'].round(1)
        display_data['distance_nm'] = display_data['distance_nm'].round(1)
        display_data['drift_speed_kmh'] = display_data['drift_speed_kmh'].round(2)
        
        # Select columns for display
        display_columns = [
            'platform_number', 'distance_km', 'distance_nm', 'eta', 
            'drift_speed_kmh', 'institution', 'date'
        ]
        
        st.dataframe(
            display_data[display_columns],
            use_container_width=True
        )
        
        # Summary statistics
        st.markdown("### 📈 Summary Statistics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Closest Float", f"{nearest_floats.iloc[0]['distance_km']:.1f} km")
        with col2:
            st.metric("Average Distance", f"{nearest_floats['distance_km'].mean():.1f} km")
        with col3:
            st.metric("Farthest Float", f"{nearest_floats['distance_km'].max():.1f} km")
        with col4:
            st.metric("Active Floats", len(nearest_floats))
        
        # Export options
        st.markdown("### 💾 Export Results")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📄 Export CSV"):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"nearest_floats_{timestamp}.csv"
                nearest_floats.to_csv(filename, index=False)
                st.success(f"Results exported to {filename}")
        
        with col2:
            if st.button("🚨 Export Alerts JSON"):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"proximity_alerts_{timestamp}.json"
                with open(filename, 'w') as f:
                    json.dump(alerts, f, indent=2, default=str)
                st.success(f"Alerts exported to {filename}")
        
        with col3:
            if st.button("📊 Export Summary"):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                summary = {
                    'target_location': target_location,
                    'search_parameters': {
                        'max_floats': max_floats,
                        'max_distance': max_distance
                    },
                    'results': {
                        'total_found': len(nearest_floats),
                        'closest_distance': float(nearest_floats.iloc[0]['distance_km']),
                        'average_distance': float(nearest_floats['distance_km'].mean())
                    },
                    'alerts': alerts,
                    'timestamp': datetime.now().isoformat()
                }
                
                filename = f"proximity_summary_{timestamp}.json"
                with open(filename, 'w') as f:
                    json.dump(summary, f, indent=2, default=str)
                st.success(f"Summary exported to {filename}")


if __name__ == "__main__":
    render_proximity_alerting_interface()
