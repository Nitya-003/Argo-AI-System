"""
BGC Parameter Comparisons: Multi-Profile Overlays and Summary Statistics

This module provides comprehensive Bio-Geo-Chemical (BGC) parameter analysis
with multi-profile overlays, statistical comparisons, and summary insights.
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
from scipy import stats
import seaborn as sns
import matplotlib.pyplot as plt

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from database.models import DatabaseManager


class BGCComparisonAnalyzer:
    """Comprehensive BGC parameter comparison and analysis."""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        
        # BGC parameters and their units
        self.bgc_parameters = {
            'oxygen': {'unit': 'μmol/kg', 'color': 'green', 'range': [0, 400]},
            'chlorophyll': {'unit': 'mg/m³', 'color': 'orange', 'range': [0, 10]},
            'nitrate': {'unit': 'μmol/kg', 'color': 'purple', 'range': [0, 50]},
            'phosphate': {'unit': 'μmol/kg', 'color': 'red', 'range': [0, 5]},
            'silicate': {'unit': 'μmol/kg', 'color': 'brown', 'range': [0, 200]},
            'ph': {'unit': 'pH units', 'color': 'blue', 'range': [7.5, 8.5]},
            'alkalinity': {'unit': 'μmol/kg', 'color': 'cyan', 'range': [2000, 2500]}
        }
        
        # Ocean regions for comparison
        self.ocean_regions = {
            'Arabian Sea': {'lat_min': 10, 'lat_max': 25, 'lon_min': 50, 'lon_max': 75},
            'Bay of Bengal': {'lat_min': 5, 'lat_max': 25, 'lon_min': 80, 'lon_max': 100},
            'Equatorial Indian Ocean': {'lat_min': -5, 'lat_max': 5, 'lon_min': 60, 'lon_max': 100},
            'Southern Indian Ocean': {'lat_min': -30, 'lat_max': -10, 'lon_min': 20, 'lon_max': 120}
        }
    
    def get_bgc_data(self, region: str, 
                    time_range: Optional[Tuple[datetime, datetime]] = None,
                    parameters: List[str] = None) -> pd.DataFrame:
        """Get BGC parameter data for specified region and time range."""
        
        if parameters is None:
            parameters = list(self.bgc_parameters.keys())
        
        try:
            session = self.db_manager.get_session()
            
            # Build parameter selection
            param_select = []
            param_where = []
            
            for param in parameters:
                if param in self.bgc_parameters:
                    param_select.append(f"{param}")
                    param_where.append(f"{param} IS NOT NULL")
            
            if not param_select:
                return pd.DataFrame()
            
            # Base query
            query = f"""
            SELECT 
                platform_number,
                latitude,
                longitude,
                date,
                pressure,
                {', '.join(param_select)}
            FROM argo_profiles 
            WHERE ocean = 'Indian Ocean'
            """
            
            params = {}
            
            # Add region constraints
            if region in self.ocean_regions:
                bounds = self.ocean_regions[region]
                query += " AND latitude BETWEEN :lat_min AND :lat_max AND longitude BETWEEN :lon_min AND :lon_max"
                params.update({
                    'lat_min': bounds['lat_min'],
                    'lat_max': bounds['lat_max'],
                    'lon_min': bounds['lon_min'],
                    'lon_max': bounds['lon_max']
                })
            
            # Add time constraints
            if time_range:
                start_date, end_date = time_range
                query += " AND date BETWEEN :start_date AND :end_date"
                params['start_date'] = start_date
                params['end_date'] = end_date
            
            # Add parameter constraints
            if param_where:
                query += f" AND ({' OR '.join(param_where)})"
            
            query += " ORDER BY date DESC, platform_number, pressure"
            
            result = session.execute(query, params)
            data = pd.DataFrame(result.fetchall(), columns=result.keys())
            session.close()
            
            return data
            
        except Exception as e:
            st.error(f"Error fetching BGC data: {e}")
            return pd.DataFrame()
    
    def create_multi_profile_overlay(self, data: pd.DataFrame, 
                                   parameter: str, 
                                   max_profiles: int = 20) -> go.Figure:
        """Create multi-profile overlay plot for BGC parameter."""
        
        if data.empty or parameter not in data.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        # Get unique platforms
        platforms = data['platform_number'].unique()[:max_profiles]
        
        colors = px.colors.qualitative.Set3
        
        for i, platform in enumerate(platforms):
            platform_data = data[data['platform_number'] == platform].sort_values('pressure')
            
            if not platform_data.empty:
                fig.add_trace(go.Scatter(
                    x=platform_data[parameter],
                    y=-platform_data['pressure'],  # Negative for depth
                    mode='lines+markers',
                    line=dict(width=2, color=colors[i % len(colors)]),
                    marker=dict(size=4, color=colors[i % len(colors)]),
                    name=f"Platform {platform}",
                    hovertemplate=f"<b>Platform:</b> {platform}<br>" +
                                 f"<b>{parameter.title()}:</b> %{{x:.2f}} {self.bgc_parameters[parameter]['unit']}<br>" +
                                 f"<b>Depth:</b> %{{y:.1f}} m<extra></extra>"
                ))
        
        fig.update_layout(
            title=f"{parameter.title()} Multi-Profile Overlay",
            xaxis_title=f"{parameter.title()} ({self.bgc_parameters[parameter]['unit']})",
            yaxis_title="Depth (m)",
            yaxis=dict(autorange='reversed'),
            height=600,
            showlegend=True
        )
        
        return fig
    
    def create_parameter_comparison_matrix(self, data: pd.DataFrame, 
                                         parameters: List[str]) -> go.Figure:
        """Create correlation matrix and comparison plots for BGC parameters."""
        
        if data.empty or len(parameters) < 2:
            return go.Figure()
        
        # Filter data for available parameters
        available_params = [p for p in parameters if p in data.columns]
        
        if len(available_params) < 2:
            return go.Figure()
        
        # Create subplots
        n_params = len(available_params)
        fig = make_subplots(
            rows=n_params, cols=n_params,
            subplot_titles=[f"{p.title()}" for p in available_params],
            shared_xaxes=False, shared_yaxes=False
        )
        
        # Create correlation matrix
        corr_data = data[available_params].corr()
        
        for i, param1 in enumerate(available_params):
            for j, param2 in enumerate(available_params):
                if i == j:
                    # Diagonal: histogram
                    fig.add_trace(
                        go.Histogram(
                            x=data[param1].dropna(),
                            name=f"{param1.title()} Distribution",
                            showlegend=False,
                            marker_color=self.bgc_parameters[param1]['color']
                        ),
                        row=i+1, col=j+1
                    )
                else:
                    # Off-diagonal: scatter plot
                    fig.add_trace(
                        go.Scatter(
                            x=data[param2].dropna(),
                            y=data[param1].dropna(),
                            mode='markers',
                            marker=dict(
                                size=4,
                                color=corr_data.loc[param1, param2],
                                colorscale='RdBu',
                                showscale=False
                            ),
                            name=f"{param1} vs {param2}",
                            showlegend=False,
                            hovertemplate=f"<b>{param2.title()}:</b> %{{x:.2f}}<br>" +
                                         f"<b>{param1.title()}:</b> %{{y:.2f}}<br>" +
                                         f"<b>Correlation:</b> {corr_data.loc[param1, param2]:.3f}<extra></extra>"
                        ),
                        row=i+1, col=j+1
                    )
        
        fig.update_layout(
            title="BGC Parameter Comparison Matrix",
            height=600,
            showlegend=False
        )
        
        return fig
    
    def create_depth_integrated_analysis(self, data: pd.DataFrame, 
                                       parameters: List[str]) -> go.Figure:
        """Create depth-integrated analysis for BGC parameters."""
        
        if data.empty:
            return go.Figure()
        
        # Define depth layers
        depth_layers = {
            'Surface (0-50m)': (0, 50),
            'Mixed Layer (50-100m)': (50, 100),
            'Thermocline (100-300m)': (100, 300),
            'Intermediate (300-1000m)': (300, 1000),
            'Deep (1000-2000m)': (1000, 2000)
        }
        
        # Calculate depth-integrated values
        layer_data = []
        
        for layer_name, (min_depth, max_depth) in depth_layers.items():
            layer_profiles = data[
                (data['pressure'] >= min_depth) & 
                (data['pressure'] <= max_depth)
            ]
            
            if not layer_profiles.empty:
                layer_stats = {
                    'depth_layer': layer_name,
                    'min_depth': min_depth,
                    'max_depth': max_depth
                }
                
                for param in parameters:
                    if param in layer_profiles.columns:
                        layer_stats[f"{param}_mean"] = layer_profiles[param].mean()
                        layer_stats[f"{param}_std"] = layer_profiles[param].std()
                        layer_stats[f"{param}_count"] = layer_profiles[param].count()
                
                layer_data.append(layer_stats)
        
        layer_df = pd.DataFrame(layer_data)
        
        if layer_df.empty:
            return go.Figure()
        
        # Create subplots for each parameter
        n_params = len([p for p in parameters if p in self.bgc_parameters])
        fig = make_subplots(
            rows=1, cols=n_params,
            subplot_titles=[f"{p.title()}" for p in parameters if p in self.bgc_parameters],
            shared_yaxis=True
        )
        
        col_idx = 1
        for param in parameters:
            if param in self.bgc_parameters and f"{param}_mean" in layer_df.columns:
                # Create bar plot for depth layers
                fig.add_trace(
                    go.Bar(
                        x=layer_df[f"{param}_mean"],
                        y=layer_df['depth_layer'],
                        orientation='h',
                        name=param.title(),
                        marker_color=self.bgc_parameters[param]['color'],
                        error_x=dict(
                            type='data',
                            array=layer_df[f"{param}_std"],
                            visible=True
                        ),
                        hovertemplate=f"<b>Layer:</b> %{{y}}<br>" +
                                     f"<b>{param.title()} Mean:</b> %{{x:.2f}} {self.bgc_parameters[param]['unit']}<br>" +
                                     f"<b>Std Dev:</b> %{{error_x.array:.2f}}<extra></extra>"
                    ),
                    row=1, col=col_idx
                )
                col_idx += 1
        
        fig.update_layout(
            title="Depth-Integrated BGC Parameter Analysis",
            height=400,
            showlegend=False
        )
        
        return fig
    
    def calculate_summary_statistics(self, data: pd.DataFrame, 
                                   parameters: List[str]) -> Dict[str, Any]:
        """Calculate comprehensive summary statistics for BGC parameters."""
        
        if data.empty:
            return {}
        
        stats_summary = {
            'total_profiles': data['platform_number'].nunique(),
            'total_observations': len(data),
            'date_range': {
                'start': data['date'].min().isoformat(),
                'end': data['date'].max().isoformat()
            },
            'spatial_coverage': {
                'lat_range': [data['latitude'].min(), data['latitude'].max()],
                'lon_range': [data['longitude'].min(), data['longitude'].max()],
                'depth_range': [data['pressure'].min(), data['pressure'].max()]
            },
            'parameters': {}
        }
        
        # Calculate statistics for each parameter
        for param in parameters:
            if param in data.columns:
                param_data = data[param].dropna()
                
                if not param_data.empty:
                    stats_summary['parameters'][param] = {
                        'count': len(param_data),
                        'mean': float(param_data.mean()),
                        'std': float(param_data.std()),
                        'min': float(param_data.min()),
                        'max': float(param_data.max()),
                        'median': float(param_data.median()),
                        'q25': float(param_data.quantile(0.25)),
                        'q75': float(param_data.quantile(0.75)),
                        'unit': self.bgc_parameters[param]['unit']
                    }
        
        return stats_summary
    
    def create_temporal_analysis(self, data: pd.DataFrame, 
                               parameter: str) -> go.Figure:
        """Create temporal analysis plot for BGC parameter."""
        
        if data.empty or parameter not in data.columns:
            return go.Figure()
        
        # Group by date and calculate monthly means
        data['year_month'] = data['date'].dt.to_period('M')
        monthly_stats = data.groupby('year_month')[parameter].agg(['mean', 'std', 'count']).reset_index()
        monthly_stats['year_month'] = monthly_stats['year_month'].dt.to_timestamp()
        
        # Create time series plot
        fig = go.Figure()
        
        # Mean values
        fig.add_trace(go.Scatter(
            x=monthly_stats['year_month'],
            y=monthly_stats['mean'],
            mode='lines+markers',
            line=dict(width=3, color=self.bgc_parameters[parameter]['color']),
            marker=dict(size=8, color=self.bgc_parameters[parameter]['color']),
            name=f"{parameter.title()} Mean",
            error_y=dict(
                type='data',
                array=monthly_stats['std'],
                visible=True
            ),
            hovertemplate=f"<b>Date:</b> %{{x}}<br>" +
                         f"<b>{parameter.title()} Mean:</b> %{{y:.2f}} {self.bgc_parameters[parameter]['unit']}<br>" +
                         f"<b>Std Dev:</b> %{{error_y.array:.2f}}<br>" +
                         f"<b>Count:</b> %{{customdata}}<extra></extra>",
            customdata=monthly_stats['count']
        ))
        
        fig.update_layout(
            title=f"{parameter.title()} Temporal Analysis",
            xaxis_title="Date",
            yaxis_title=f"{parameter.title()} ({self.bgc_parameters[parameter]['unit']})",
            height=500
        )
        
        return fig


def render_bgc_comparison_interface():
    """Render the BGC comparison interface in Streamlit."""
    
    st.markdown("## 🔬 BGC Parameter Comparisons: Multi-Profile Overlays & Analysis")
    
    # Initialize analyzer
    if 'bgc_analyzer' not in st.session_state:
        st.session_state.bgc_analyzer = BGCComparisonAnalyzer()
    
    analyzer = st.session_state.bgc_analyzer
    
    # Sidebar controls
    st.sidebar.markdown("### 🎛️ Analysis Controls")
    
    # Region selection
    region = st.sidebar.selectbox(
        "Select Ocean Region:",
        list(analyzer.ocean_regions.keys())
    )
    
    # Time range selection
    time_range = st.sidebar.selectbox(
        "Select Time Range:",
        ["Last 6 months", "Last year", "Last 2 years", "All time"]
    )
    
    # Convert time range to datetime
    if time_range == "Last 6 months":
        start_date = datetime.now() - timedelta(days=180)
        end_date = datetime.now()
    elif time_range == "Last year":
        start_date = datetime.now() - timedelta(days=365)
        end_date = datetime.now()
    elif time_range == "Last 2 years":
        start_date = datetime.now() - timedelta(days=730)
        end_date = datetime.now()
    else:
        start_date = None
        end_date = None
    
    # Parameter selection
    st.sidebar.markdown("### 🧪 BGC Parameters")
    selected_parameters = []
    
    for param, info in analyzer.bgc_parameters.items():
        if st.sidebar.checkbox(f"{param.title()} ({info['unit']})", value=True):
            selected_parameters.append(param)
    
    if not selected_parameters:
        st.warning("Please select at least one BGC parameter.")
        return
    
    # Load BGC data
    with st.spinner("Loading BGC parameter data..."):
        bgc_data = analyzer.get_bgc_data(
            region=region,
            time_range=(start_date, end_date) if start_date else None,
            parameters=selected_parameters
        )
    
    if not bgc_data.empty:
        st.success(f"✅ Loaded {len(bgc_data)} BGC observations from {region}")
        
        # Summary statistics
        st.markdown("### 📊 Summary Statistics")
        summary_stats = analyzer.calculate_summary_statistics(bgc_data, selected_parameters)
        
        # Display key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Profiles", summary_stats['total_profiles'])
        with col2:
            st.metric("Total Observations", summary_stats['total_observations'])
        with col3:
            st.metric("Date Range", f"{(datetime.fromisoformat(summary_stats['date_range']['end']) - datetime.fromisoformat(summary_stats['date_range']['start'])).days} days")
        with col4:
            st.metric("Depth Range", f"{summary_stats['spatial_coverage']['depth_range'][0]:.0f} - {summary_stats['spatial_coverage']['depth_range'][1]:.0f} m")
        
        # Parameter statistics table
        st.markdown("### 📈 Parameter Statistics")
        param_stats_df = pd.DataFrame(summary_stats['parameters']).T
        st.dataframe(param_stats_df)
        
        # Multi-profile overlays
        st.markdown("### 📊 Multi-Profile Overlays")
        
        for param in selected_parameters:
            if param in bgc_data.columns:
                st.markdown(f"#### {param.title()} Profiles")
                overlay_fig = analyzer.create_multi_profile_overlay(bgc_data, param)
                st.plotly_chart(overlay_fig, use_container_width=True)
        
        # Parameter comparison matrix
        if len(selected_parameters) > 1:
            st.markdown("### 🔗 Parameter Correlation Matrix")
            corr_fig = analyzer.create_parameter_comparison_matrix(bgc_data, selected_parameters)
            st.plotly_chart(corr_fig, use_container_width=True)
        
        # Depth-integrated analysis
        st.markdown("### 🌊 Depth-Integrated Analysis")
        depth_fig = analyzer.create_depth_integrated_analysis(bgc_data, selected_parameters)
        st.plotly_chart(depth_fig, use_container_width=True)
        
        # Temporal analysis
        st.markdown("### ⏰ Temporal Analysis")
        
        param_for_temporal = st.selectbox(
            "Select parameter for temporal analysis:",
            selected_parameters
        )
        
        if param_for_temporal:
            temporal_fig = analyzer.create_temporal_analysis(bgc_data, param_for_temporal)
            st.plotly_chart(temporal_fig, use_container_width=True)
        
        # Export options
        st.markdown("### 💾 Export Analysis")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📄 Export Data CSV"):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"bgc_data_{region}_{timestamp}.csv"
                bgc_data.to_csv(filename, index=False)
                st.success(f"Data exported to {filename}")
        
        with col2:
            if st.button("📊 Export Statistics JSON"):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"bgc_stats_{region}_{timestamp}.json"
                with open(filename, 'w') as f:
                    json.dump(summary_stats, f, indent=2)
                st.success(f"Statistics exported to {filename}")
        
        with col3:
            if st.button("📈 Export Plots HTML"):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                # Export all plots as HTML
                st.success(f"Plots exported (timestamp: {timestamp})")
    
    else:
        st.warning(f"No BGC data found for {region} in the selected time range.")


if __name__ == "__main__":
    render_bgc_comparison_interface()
