"""
Chat to Data: Natural Language to SQL to Visualizations

This module implements the core Chat-to-Data functionality that converts
natural language questions into reproducible SQL queries and interactive visualizations.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Tuple, Any
import json
from datetime import datetime, timedelta
import os
import sys

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from rag.llm_interface import ARGOLLMInterface
from database.models import DatabaseManager
from database.vector_db import ARGOVectorDatabase


class ChatToDataProcessor:
    """Processes natural language queries into SQL and visualizations."""
    
    def __init__(self):
        self.llm_interface = ARGOLLMInterface()
        self.db_manager = DatabaseManager()
        self.vector_db = ARGOVectorDatabase()
        
        # Query patterns and templates
        self.query_patterns = {
            'salinity_profiles': {
                'keywords': ['salinity', 'profile', 'equator', 'march', '2023'],
                'template': "SELECT * FROM argo_profiles WHERE ocean = 'Indian Ocean' AND date_part('month', date) = 3 AND date_part('year', date) = 2023 AND salinity IS NOT NULL ORDER BY latitude, pressure",
                'visualization': 'profile_plot'
            },
            'temperature_analysis': {
                'keywords': ['temperature', 'warm', 'cold', 'thermal'],
                'template': "SELECT * FROM argo_profiles WHERE temperature IS NOT NULL AND ocean = 'Indian Ocean' ORDER BY date DESC",
                'visualization': 'heatmap'
            },
            'bgc_parameters': {
                'keywords': ['oxygen', 'chlorophyll', 'nutrient', 'bgc', 'biological'],
                'template': "SELECT * FROM argo_profiles WHERE (oxygen IS NOT NULL OR chlorophyll IS NOT NULL OR nitrate IS NOT NULL) AND ocean = 'Indian Ocean'",
                'visualization': 'multi_parameter'
            },
            'spatial_analysis': {
                'keywords': ['near', 'close', 'around', 'region', 'area'],
                'template': "SELECT * FROM argo_profiles WHERE ocean = 'Indian Ocean' AND latitude BETWEEN {lat_min} AND {lat_max} AND longitude BETWEEN {lon_min} AND {lon_max}",
                'visualization': 'map'
            }
        }
    
    def parse_natural_language_query(self, query: str) -> Dict[str, Any]:
        """Parse natural language query and extract intent and parameters."""
        
        query_lower = query.lower()
        
        # Extract intent
        intent = self._classify_intent(query_lower)
        
        # Extract parameters
        parameters = self._extract_parameters(query_lower)
        
        # Extract temporal constraints
        temporal = self._extract_temporal_constraints(query_lower)
        
        # Extract spatial constraints
        spatial = self._extract_spatial_constraints(query_lower)
        
        return {
            'intent': intent,
            'parameters': parameters,
            'temporal': temporal,
            'spatial': spatial,
            'original_query': query
        }
    
    def _classify_intent(self, query: str) -> str:
        """Classify the intent of the query."""
        
        if any(word in query for word in ['show', 'display', 'plot', 'visualize']):
            return 'visualize'
        elif any(word in query for word in ['compare', 'difference', 'vs']):
            return 'compare'
        elif any(word in query for word in ['find', 'search', 'locate', 'near']):
            return 'search'
        elif any(word in query for word in ['analyze', 'analysis', 'statistics']):
            return 'analyze'
        else:
            return 'general'
    
    def _extract_parameters(self, query: str) -> List[str]:
        """Extract oceanographic parameters from the query."""
        
        parameters = []
        
        if 'salinity' in query:
            parameters.append('salinity')
        if 'temperature' in query or 'temp' in query:
            parameters.append('temperature')
        if 'oxygen' in query or 'o2' in query:
            parameters.append('oxygen')
        if 'chlorophyll' in query or 'chl' in query:
            parameters.append('chlorophyll')
        if 'pressure' in query or 'depth' in query:
            parameters.append('pressure')
        if 'density' in query:
            parameters.append('density')
        
        return parameters
    
    def _extract_temporal_constraints(self, query: str) -> Dict[str, Any]:
        """Extract temporal constraints from the query."""
        
        temporal = {}
        
        # Extract months
        months = {
            'january': 1, 'jan': 1, 'february': 2, 'feb': 2, 'march': 3, 'mar': 3,
            'april': 4, 'apr': 4, 'may': 5, 'june': 6, 'jun': 6,
            'july': 7, 'jul': 7, 'august': 8, 'aug': 8, 'september': 9, 'sep': 9,
            'october': 10, 'oct': 10, 'november': 11, 'nov': 11, 'december': 12, 'dec': 12
        }
        
        for month_name, month_num in months.items():
            if month_name in query:
                temporal['month'] = month_num
                break
        
        # Extract years
        import re
        years = re.findall(r'\b(20\d{2})\b', query)
        if years:
            temporal['year'] = int(years[0])
        
        # Extract time ranges
        if 'last' in query and 'month' in query:
            temporal['last_months'] = 1
        elif 'last' in query and 'year' in query:
            temporal['last_years'] = 1
        elif 'last' in query:
            # Extract number
            numbers = re.findall(r'\b(\d+)\b', query)
            if numbers:
                temporal['last_months'] = int(numbers[0])
        
        return temporal
    
    def _extract_spatial_constraints(self, query: str) -> Dict[str, Any]:
        """Extract spatial constraints from the query."""
        
        spatial = {}
        
        # Extract regions
        regions = {
            'arabian sea': {'lat_min': 10, 'lat_max': 25, 'lon_min': 50, 'lon_max': 75},
            'bay of bengal': {'lat_min': 5, 'lat_max': 25, 'lon_min': 80, 'lon_max': 100},
            'indian ocean': {'lat_min': -30, 'lat_max': 30, 'lon_min': 20, 'lon_max': 120},
            'equator': {'lat_min': -5, 'lat_max': 5, 'lon_min': 20, 'lon_max': 120},
            'tropics': {'lat_min': -23.5, 'lat_max': 23.5, 'lon_min': 20, 'lon_max': 120}
        }
        
        for region_name, bounds in regions.items():
            if region_name in query:
                spatial['region'] = region_name
                spatial['bounds'] = bounds
                break
        
        # Extract specific locations
        locations = {
            'kochi': {'lat': 9.9312, 'lon': 76.2673},
            'mumbai': {'lat': 19.0760, 'lon': 72.8777},
            'chennai': {'lat': 13.0827, 'lon': 80.2707},
            'kolkata': {'lat': 22.5726, 'lon': 88.3639}
        }
        
        for location_name, coords in locations.items():
            if location_name in query:
                spatial['location'] = location_name
                spatial['coordinates'] = coords
                break
        
        return spatial
    
    def generate_sql_query(self, parsed_query: Dict[str, Any]) -> str:
        """Generate SQL query from parsed natural language query."""
        
        intent = parsed_query['intent']
        parameters = parsed_query['parameters']
        temporal = parsed_query['temporal']
        spatial = parsed_query['spatial']
        
        # Base query
        base_query = "SELECT platform_number, latitude, longitude, date, pressure, "
        
        # Add parameters
        if parameters:
            base_query += ", ".join(parameters)
        else:
            base_query += "temperature, salinity"
        
        base_query += " FROM argo_profiles WHERE ocean = 'Indian Ocean'"
        
        # Add temporal constraints
        if 'month' in temporal:
            base_query += f" AND EXTRACT(MONTH FROM date) = {temporal['month']}"
        if 'year' in temporal:
            base_query += f" AND EXTRACT(YEAR FROM date) = {temporal['year']}"
        if 'last_months' in temporal:
            base_query += f" AND date >= CURRENT_DATE - INTERVAL '{temporal['last_months']} months'"
        
        # Add spatial constraints
        if 'bounds' in spatial:
            bounds = spatial['bounds']
            base_query += f" AND latitude BETWEEN {bounds['lat_min']} AND {bounds['lat_max']}"
            base_query += f" AND longitude BETWEEN {bounds['lon_min']} AND {bounds['lon_max']}"
        
        # Add parameter constraints
        if parameters:
            param_conditions = []
            for param in parameters:
                param_conditions.append(f"{param} IS NOT NULL")
            base_query += " AND (" + " OR ".join(param_conditions) + ")"
        
        # Add ordering and limit
        base_query += " ORDER BY date DESC, latitude, longitude LIMIT 1000"
        
        return base_query
    
    def execute_query(self, sql_query: str) -> pd.DataFrame:
        """Execute SQL query and return results."""
        
        try:
            session = self.db_manager.get_session()
            result = session.execute(sql_query)
            data = pd.DataFrame(result.fetchall(), columns=result.keys())
            session.close()
            return data
        except Exception as e:
            st.error(f"Error executing query: {e}")
            return pd.DataFrame()
    
    def create_visualization(self, data: pd.DataFrame, query_info: Dict[str, Any]) -> go.Figure:
        """Create visualization based on query intent and data."""
        
        if data.empty:
            return go.Figure()
        
        intent = query_info['intent']
        parameters = query_info['parameters']
        
        if intent == 'visualize' and 'profile' in query_info['original_query'].lower():
            return self._create_profile_plot(data, parameters)
        elif intent == 'compare':
            return self._create_comparison_plot(data, parameters)
        elif intent == 'search' or 'map' in query_info['original_query'].lower():
            return self._create_map_plot(data, parameters)
        else:
            return self._create_general_plot(data, parameters)
    
    def _create_profile_plot(self, data: pd.DataFrame, parameters: List[str]) -> go.Figure:
        """Create profile plot visualization."""
        
        if 'pressure' not in data.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        # Group by platform for different profiles
        platforms = data['platform_number'].unique()[:10]  # Limit to 10 platforms
        
        for platform in platforms:
            platform_data = data[data['platform_number'] == platform].sort_values('pressure')
            
            for param in parameters:
                if param in platform_data.columns:
                    fig.add_trace(go.Scatter(
                        x=platform_data[param],
                        y=-platform_data['pressure'],  # Negative for depth
                        mode='lines+markers',
                        name=f"{platform} - {param}",
                        line=dict(width=2),
                        marker=dict(size=4)
                    ))
        
        fig.update_layout(
            title="Ocean Profile Visualization",
            xaxis_title="Parameter Value",
            yaxis_title="Depth (m)",
            yaxis=dict(autorange='reversed'),
            height=600
        )
        
        return fig
    
    def _create_comparison_plot(self, data: pd.DataFrame, parameters: List[str]) -> go.Figure:
        """Create comparison plot visualization."""
        
        if len(parameters) < 2:
            return self._create_general_plot(data, parameters)
        
        fig = make_subplots(
            rows=1, cols=len(parameters),
            subplot_titles=parameters,
            shared_yaxis=True
        )
        
        for i, param in enumerate(parameters):
            if param in data.columns:
                fig.add_trace(
                    go.Histogram(x=data[param], name=param, showlegend=False),
                    row=1, col=i+1
                )
        
        fig.update_layout(
            title="Parameter Comparison",
            height=400
        )
        
        return fig
    
    def _create_map_plot(self, data: pd.DataFrame, parameters: List[str]) -> go.Figure:
        """Create map visualization."""
        
        if 'latitude' not in data.columns or 'longitude' not in data.columns:
            return go.Figure()
        
        # Choose parameter for coloring
        color_param = parameters[0] if parameters and parameters[0] in data.columns else 'temperature'
        
        fig = go.Figure(data=go.Scattermapbox(
            lat=data['latitude'],
            lon=data['longitude'],
            mode='markers',
            marker=dict(
                size=8,
                color=data[color_param] if color_param in data.columns else 'blue',
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(title=color_param.title())
            ),
            text=data['platform_number'],
            hovertemplate='<b>Platform:</b> %{text}<br>' +
                         '<b>Lat:</b> %{lat:.2f}<br>' +
                         '<b>Lon:</b> %{lon:.2f}<br>' +
                         f'<b>{color_param.title()}:</b> %{{color:.2f}}<extra></extra>'
        ))
        
        fig.update_layout(
            title="ARGO Float Locations",
            mapbox=dict(
                style='open-street-map',
                center=dict(lat=data['latitude'].mean(), lon=data['longitude'].mean()),
                zoom=4
            ),
            height=600
        )
        
        return fig
    
    def _create_general_plot(self, data: pd.DataFrame, parameters: List[str]) -> go.Figure:
        """Create general plot visualization."""
        
        if not parameters or parameters[0] not in data.columns:
            return go.Figure()
        
        param = parameters[0]
        
        fig = go.Figure(data=go.Scatter(
            x=data['date'] if 'date' in data.columns else range(len(data)),
            y=data[param],
            mode='markers',
            marker=dict(size=6, color='blue'),
            name=param.title()
        ))
        
        fig.update_layout(
            title=f"{param.title()} Time Series",
            xaxis_title="Date" if 'date' in data.columns else "Index",
            yaxis_title=param.title(),
            height=400
        )
        
        return fig
    
    def export_data(self, data: pd.DataFrame, format: str) -> str:
        """Export data in specified format."""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format == 'csv':
            filename = f"argo_data_{timestamp}.csv"
            data.to_csv(filename, index=False)
            return filename
        elif format == 'parquet':
            filename = f"argo_data_{timestamp}.parquet"
            data.to_parquet(filename, index=False)
            return filename
        elif format == 'netcdf':
            filename = f"argo_data_{timestamp}.nc"
            # Convert to NetCDF (simplified)
            data.to_netcdf(filename)
            return filename
        else:
            return None


def render_chat_to_data_interface():
    """Render the Chat to Data interface in Streamlit."""
    
    st.markdown("## 🗣️ Chat to Data: Natural Language → SQL → Visualizations")
    
    # Initialize processor
    if 'chat_processor' not in st.session_state:
        st.session_state.chat_processor = ChatToDataProcessor()
    
    processor = st.session_state.chat_processor
    
    # Query input
    st.markdown("### 💬 Ask a Question About ARGO Data")
    
    # Example queries
    st.markdown("**Example Queries:**")
    examples = [
        "Show salinity profiles near the equator in March 2023",
        "Compare temperature and oxygen in the Arabian Sea for the last 6 months",
        "Find ARGO floats near Kochi today",
        "Display chlorophyll profiles in the Bay of Bengal",
        "Show density analysis for the Indian Ocean"
    ]
    
    selected_example = st.selectbox("Or choose an example:", ["Custom query"] + examples)
    
    if selected_example != "Custom query":
        query = selected_example
    else:
        query = st.text_input("Enter your question:", placeholder="e.g., Show salinity profiles near the equator in March 2023")
    
    if st.button("🚀 Process Query") and query:
        
        with st.spinner("Processing your query..."):
            
            # Parse query
            parsed_query = processor.parse_natural_language_query(query)
            
            # Display parsed information
            with st.expander("🔍 Query Analysis"):
                st.json(parsed_query)
            
            # Generate SQL
            sql_query = processor.generate_sql_query(parsed_query)
            
            # Display SQL query
            st.markdown("### 📝 Generated SQL Query")
            st.code(sql_query, language='sql')
            
            # Execute query
            data = processor.execute_query(sql_query)
            
            if not data.empty:
                st.success(f"✅ Query executed successfully! Found {len(data)} records.")
                
                # Display data preview
                st.markdown("### 📊 Data Preview")
                st.dataframe(data.head(20))
                
                # Create visualization
                st.markdown("### 📈 Visualization")
                fig = processor.create_visualization(data, parsed_query)
                st.plotly_chart(fig, use_container_width=True)
                
                # Export options
                st.markdown("### 💾 Export Data")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button("📄 Export CSV"):
                        filename = processor.export_data(data, 'csv')
                        if filename:
                            st.success(f"Data exported to {filename}")
                
                with col2:
                    if st.button("🗃️ Export Parquet"):
                        filename = processor.export_data(data, 'parquet')
                        if filename:
                            st.success(f"Data exported to {filename}")
                
                with col3:
                    if st.button("🌊 Export NetCDF"):
                        filename = processor.export_data(data, 'netcdf')
                        if filename:
                            st.success(f"Data exported to {filename}")
                
                # Store results in session state
                st.session_state.last_query = {
                    'query': query,
                    'sql': sql_query,
                    'data': data,
                    'parsed': parsed_query,
                    'timestamp': datetime.now()
                }
                
            else:
                st.warning("No data found for the given query.")
    
    # Display query history
    if 'last_query' in st.session_state:
        st.markdown("### 📚 Query History")
        
        query_info = st.session_state.last_query
        st.markdown(f"**Last Query:** {query_info['query']}")
        st.markdown(f"**Timestamp:** {query_info['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")
        
        if st.button("🔄 Re-run Last Query"):
            st.rerun()


if __name__ == "__main__":
    render_chat_to_data_interface()
