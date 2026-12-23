"""
ARGO AI System - Main Streamlit Dashboard

This is the main dashboard application that provides an interactive interface
for querying and visualizing ARGO float data using natural language.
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
import io
from datetime import datetime, timedelta
import logging

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from database.models import DatabaseManager
from database.vector_db import ARGOVectorDatabase
from rag.llm_interface import ARGOLLMInterface, ARGOQueryProcessor
from rag.sql_translator import ARGOSQLTranslator
from utils.data_export import DataExporter


class DemoQueryProcessor:
    """Demo query processor that works without database connections."""
    
    def __init__(self, llm_interface):
        self.llm_interface = llm_interface
        
    def process_query(self, user_query: str):
        """Process query in demo mode."""
        # Create sample demo data
        demo_data = pd.DataFrame({
            'platform_number': ['2902119', '2902120', '2902121'],
            'latitude': [15.5, 16.2, 14.8],
            'longitude': [72.3, 73.1, 71.9],
            'ocean': ['Indian Ocean', 'Indian Ocean', 'Indian Ocean'],
            'date': ['2023-03-15', '2023-03-16', '2023-03-17'],
            'temperature': [28.5, 27.8, 29.1],
            'salinity': [35.2, 35.4, 35.1],
            'pressure': [5.0, 10.0, 15.0]
        })
        
        # Generate demo response
        response = self.llm_interface.generate_response(
            user_query, 
            demo_data, 
            "SELECT * FROM argo_floats WHERE ocean = 'Indian Ocean' LIMIT 3;"
        )
        
        return {
            'response': response,
            'data': demo_data,
            'sql_query': "SELECT * FROM argo_floats WHERE ocean = 'Indian Ocean' LIMIT 3;",
            'demo_mode': True
        }

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="ARGO AI System",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .assistant-message {
        background-color: #f3e5f5;
        border-left: 4px solid #9c27b0;
    }
</style>
""", unsafe_allow_html=True)


class ARGODashboard:
    """Main dashboard class for ARGO AI System."""
    
    def __init__(self):
        self.initialize_session_state()
        self.setup_database_connections()
    
    def initialize_session_state(self):
        """Initialize Streamlit session state variables."""
        if 'chat_history' not in st.session_state:
            st.session_state.chat_history = []
        
        if 'current_data' not in st.session_state:
            st.session_state.current_data = pd.DataFrame()
        
        if 'query_processor' not in st.session_state:
            st.session_state.query_processor = None
        
        if 'vector_db' not in st.session_state:
            st.session_state.vector_db = None
    
    def setup_database_connections(self):
        """Setup database connections and initialize components."""
        try:
            # Initialize database manager
            self.db_manager = DatabaseManager()
            
            # Initialize vector database
            if st.session_state.vector_db is None:
                st.session_state.vector_db = ARGOVectorDatabase()
            
            # Initialize LLM interface
            if st.session_state.query_processor is None:
                llm_interface = ARGOLLMInterface()
                st.session_state.query_processor = ARGOQueryProcessor(
                    llm_interface, self.db_manager, st.session_state.vector_db
                )
            
            return True
            
        except Exception as e:
            # Database connection failed - enable demo mode
            logger.warning(f"Database connection failed, enabling demo mode: {e}")
            
            # Initialize demo components
            self.db_manager = None
            st.session_state.vector_db = None
            
            # Initialize LLM interface in demo mode
            if st.session_state.query_processor is None:
                llm_interface = ARGOLLMInterface()
                st.session_state.query_processor = DemoQueryProcessor(llm_interface)
            
            # Show demo mode notice
            st.info("🌊 **Demo Mode**: Running without database connection. Install PostgreSQL for full functionality.")
            return True
    
    def render_header(self):
        """Render the main header."""
        st.markdown('<h1 class="main-header">🌊 ARGO AI System</h1>', unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align: center; margin-bottom: 2rem;">
            <p style="font-size: 1.2rem; color: #666;">
                AI-powered conversational system for ARGO float data exploration and visualization
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    def render_sidebar(self):
        """Render the sidebar with navigation and controls."""
        st.sidebar.title("Navigation")
        
        # Navigation
        page = st.sidebar.selectbox(
            "Choose a page",
            ["Chat Interface", "Data Explorer", "Visualizations", "Export Data", "System Status"]
        )
        
        # Quick stats
        st.sidebar.markdown("---")
        st.sidebar.markdown("### Quick Stats")
        
        try:
            session = self.db_manager.get_session()
            from database.models import ARGOFloat, ARGOProfile
            
            total_floats = session.query(ARGOFloat).count()
            total_profiles = session.query(ARGOProfile).count()
            session.close()
            
            st.sidebar.metric("Total Floats", total_floats)
            st.sidebar.metric("Total Profiles", total_profiles)
            
        except Exception as e:
            st.sidebar.error(f"Error loading stats: {e}")
        
        # Sample queries
        st.sidebar.markdown("---")
        st.sidebar.markdown("### Sample Queries")
        
        sample_queries = [
            "Show me temperature profiles in the Arabian Sea",
            "Find salinity data in March 2023",
            "Compare BGC parameters in the Bay of Bengal",
            "What are the nearest ARGO floats to this location?",
            "Show me recent data from Indian Ocean floats"
        ]
        
        for query in sample_queries:
            if st.sidebar.button(query, key=f"sample_{query}"):
                st.session_state.sample_query = query
        
        return page
    
    def render_chat_interface(self):
        """Render the chat interface."""
        st.header("💬 Chat Interface")
        st.markdown("Ask questions about ARGO float data in natural language")
        
        # Chat input
        user_input = st.text_input(
            "Ask a question about ARGO data:",
            value=st.session_state.get('sample_query', ''),
            key="chat_input"
        )
        
        # Clear sample query after use
        if 'sample_query' in st.session_state:
            del st.session_state.sample_query
        
        col1, col2 = st.columns([1, 4])
        
        with col1:
            if st.button("Send", type="primary"):
                if user_input:
                    self.process_user_query(user_input)
        
        with col2:
            if st.button("Clear Chat"):
                st.session_state.chat_history = []
                st.rerun()
        
        # Display chat history
        st.markdown("---")
        st.markdown("### Conversation History")
        
        for i, message in enumerate(st.session_state.chat_history):
            if message['type'] == 'user':
                st.markdown(f"""
                <div class="chat-message user-message">
                    <strong>You:</strong> {message['content']}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="chat-message assistant-message">
                    <strong>ARGO AI:</strong> {message['content']}
                </div>
                """, unsafe_allow_html=True)
                
                # Show data if available
                if 'data' in message and not message['data'].empty:
                    st.dataframe(message['data'].head(10))
                
                # Show follow-up questions
                if 'follow_up_questions' in message:
                    st.markdown("**Suggested follow-up questions:**")
                    for question in message['follow_up_questions']:
                        if st.button(question, key=f"followup_{i}_{question}"):
                            st.session_state.sample_query = question
                            st.rerun()
    
    def process_user_query(self, query: str):
        """Process a user query and update chat history."""
        try:
            # Add user message to history
            st.session_state.chat_history.append({
                'type': 'user',
                'content': query,
                'timestamp': datetime.now()
            })
            
            # Process query
            with st.spinner("Processing your query..."):
                result = st.session_state.query_processor.process_query(query)
            
            # Handle both demo mode and full mode responses
            if result.get('success', True) or result.get('demo_mode', False):
                # Add assistant response to history
                response_content = result['response']
                if result.get('interpretation'):
                    response_content += f"\n\n**Scientific Interpretation:**\n{result['interpretation']}"
                
                st.session_state.chat_history.append({
                    'type': 'assistant',
                    'content': response_content,
                    'data': result.get('data', pd.DataFrame()),
                    'follow_up_questions': result.get('follow_up_questions', []),
                    'timestamp': datetime.now()
                })
                
                # Update current data
                if not result.get('data', pd.DataFrame()).empty:
                    st.session_state.current_data = result['data']
            else:
                # Add error message
                st.session_state.chat_history.append({
                    'type': 'assistant',
                    'content': f"I apologize, but I encountered an error: {result.get('error', 'Unknown error')}",
                    'timestamp': datetime.now()
                })
            
            st.rerun()
            
        except Exception as e:
            st.error(f"Error processing query: {e}")
            logger.error(f"Error processing query: {e}")
    
    def render_data_explorer(self):
        """Render the data explorer interface."""
        st.header("🔍 Data Explorer")
        st.markdown("Explore ARGO float data with interactive filters")
        
        # Filters
        col1, col2, col3 = st.columns(3)
        
        with col1:
            ocean_filter = st.selectbox(
                "Ocean",
                ["All", "Indian Ocean", "Atlantic Ocean", "Pacific Ocean"]
            )
        
        with col2:
            date_range = st.date_input(
                "Date Range",
                value=(datetime.now() - timedelta(days=365), datetime.now()),
                max_value=datetime.now()
            )
        
        with col3:
            parameter_filter = st.selectbox(
                "Parameter",
                ["All", "Temperature", "Salinity", "Pressure", "Oxygen", "Chlorophyll"]
            )
        
        # Query button
        if st.button("Apply Filters", type="primary"):
            self.apply_data_filters(ocean_filter, date_range, parameter_filter)
        
        # Display current data
        if not st.session_state.current_data.empty:
            st.markdown("### Current Data")
            st.dataframe(st.session_state.current_data)
            
            # Data summary
            st.markdown("### Data Summary")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Records", len(st.session_state.current_data))
            
            with col2:
                if 'latitude' in st.session_state.current_data.columns:
                    st.metric("Unique Floats", st.session_state.current_data['platform_number'].nunique())
            
            with col3:
                if 'temperature' in st.session_state.current_data.columns:
                    temp_data = st.session_state.current_data['temperature'].dropna()
                    if not temp_data.empty:
                        st.metric("Avg Temperature", f"{temp_data.mean():.2f}°C")
            
            with col4:
                if 'salinity' in st.session_state.current_data.columns:
                    sal_data = st.session_state.current_data['salinity'].dropna()
                    if not sal_data.empty:
                        st.metric("Avg Salinity", f"{sal_data.mean():.2f}")
    
    def apply_data_filters(self, ocean: str, date_range: tuple, parameter: str):
        """Apply filters to the data."""
        try:
            # Build SQL query based on filters
            sql_parts = ["SELECT af.platform_number, af.latitude, af.longitude, af.ocean, af.juld"]
            
            if parameter != "All":
                param_mapping = {
                    "Temperature": "ap.temperature",
                    "Salinity": "ap.salinity", 
                    "Pressure": "ap.pressure",
                    "Oxygen": "ap.doxy",
                    "Chlorophyll": "ap.chla"
                }
                if parameter in param_mapping:
                    sql_parts[0] += f", {param_mapping[parameter]}"
                    sql_parts.append("FROM argo_floats af")
                    sql_parts.append("JOIN argo_profiles ap ON af.platform_number = ap.platform_number")
                else:
                    sql_parts.append("FROM argo_floats af")
            else:
                sql_parts.append("FROM argo_floats af")
            
            # Add filters
            where_conditions = []
            
            if ocean != "All":
                where_conditions.append(f"af.ocean = '{ocean}'")
            
            if date_range[0] and date_range[1]:
                start_date = date_range[0].strftime('%Y-%m-%d')
                end_date = date_range[1].strftime('%Y-%m-%d')
                where_conditions.append(f"af.juld BETWEEN '{start_date}' AND '{end_date}'")
            
            if where_conditions:
                sql_parts.append("WHERE " + " AND ".join(where_conditions))
            
            sql_parts.append("ORDER BY af.juld DESC")
            sql_parts.append("LIMIT 1000")
            
            sql_query = " ".join(sql_parts)
            
            # Execute query
            session = self.db_manager.get_session()
            result = session.execute(sql_query)
            
            if result.returns_rows:
                columns = result.keys()
                rows = result.fetchall()
                data = pd.DataFrame(rows, columns=columns)
                st.session_state.current_data = data
            else:
                st.session_state.current_data = pd.DataFrame()
            
            session.close()
            
        except Exception as e:
            st.error(f"Error applying filters: {e}")
    
    def render_visualizations(self):
        """Render the visualizations page."""
        st.header("📊 Visualizations")
        
        if st.session_state.current_data.empty:
            st.info("No data available for visualization. Please run a query first.")
            return
        
        # Visualization type selection
        viz_type = st.selectbox(
            "Visualization Type",
            ["Map View", "Time Series", "Depth Profile", "Parameter Comparison", "Statistical Analysis"]
        )
        
        if viz_type == "Map View":
            self.render_map_visualization()
        elif viz_type == "Time Series":
            self.render_time_series_visualization()
        elif viz_type == "Depth Profile":
            self.render_depth_profile_visualization()
        elif viz_type == "Parameter Comparison":
            self.render_parameter_comparison()
        elif viz_type == "Statistical Analysis":
            self.render_statistical_analysis()
    
    def render_map_visualization(self):
        """Render map visualization."""
        st.markdown("### 🌍 Map View")
        
        if 'latitude' not in st.session_state.current_data.columns or 'longitude' not in st.session_state.current_data.columns:
            st.error("Latitude and longitude data not available for mapping.")
            return
        
        # Create map
        data = st.session_state.current_data.dropna(subset=['latitude', 'longitude'])
        
        if data.empty:
            st.error("No valid location data available.")
            return
        
        # Create Folium map
        m = folium.Map(
            location=[data['latitude'].mean(), data['longitude'].mean()],
            zoom_start=6
        )
        
        # Add markers
        for idx, row in data.iterrows():
            popup_text = f"""
            Platform: {row.get('platform_number', 'N/A')}<br>
            Ocean: {row.get('ocean', 'N/A')}<br>
            Date: {row.get('juld', 'N/A')}
            """
            
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=5,
                popup=popup_text,
                color='blue',
                fill=True,
                fillColor='blue'
            ).add_to(m)
        
        # Display map
        st_folium(m, width=700, height=500)
        
        # Map statistics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Points", len(data))
        with col2:
            st.metric("Latitude Range", f"{data['latitude'].min():.2f} to {data['latitude'].max():.2f}")
        with col3:
            st.metric("Longitude Range", f"{data['longitude'].min():.2f} to {data['longitude'].max():.2f}")
    
    def render_time_series_visualization(self):
        """Render time series visualization."""
        st.markdown("### 📈 Time Series")
        
        if 'juld' not in st.session_state.current_data.columns:
            st.error("Date data not available for time series.")
            return
        
        data = st.session_state.current_data.copy()
        data['juld'] = pd.to_datetime(data['juld'])
        
        # Parameter selection
        numeric_columns = data.select_dtypes(include=[np.number]).columns
        parameter = st.selectbox("Select Parameter", numeric_columns)
        
        if parameter:
            # Create time series plot
            fig = px.line(
                data, 
                x='juld', 
                y=parameter,
                title=f'{parameter} over Time',
                labels={'juld': 'Date', parameter: parameter}
            )
            
            fig.update_layout(
                xaxis_title="Date",
                yaxis_title=parameter,
                hovermode='x unified'
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    def render_depth_profile_visualization(self):
        """Render depth profile visualization."""
        st.markdown("### 🌊 Depth Profile")
        
        if 'pressure' not in st.session_state.current_data.columns:
            st.error("Pressure data not available for depth profiles.")
            return
        
        data = st.session_state.current_data.copy()
        
        # Platform selection
        if 'platform_number' in data.columns:
            platforms = data['platform_number'].unique()
            selected_platform = st.selectbox("Select Platform", platforms)
            
            if selected_platform:
                platform_data = data[data['platform_number'] == selected_platform]
                
                # Parameter selection
                numeric_columns = platform_data.select_dtypes(include=[np.number]).columns
                parameter = st.selectbox("Select Parameter", numeric_columns, key="depth_param")
                
                if parameter:
                    # Create depth profile
                    fig = px.scatter(
                        platform_data,
                        x=parameter,
                        y='pressure',
                        title=f'{parameter} vs Pressure for Platform {selected_platform}',
                        labels={'pressure': 'Pressure (dbar)', parameter: parameter}
                    )
                    
                    # Invert y-axis for depth
                    fig.update_layout(
                        yaxis=dict(autorange="reversed"),
                        xaxis_title=parameter,
                        yaxis_title="Pressure (dbar)"
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
    
    def render_parameter_comparison(self):
        """Render parameter comparison visualization."""
        st.markdown("### 🔄 Parameter Comparison")
        
        data = st.session_state.current_data.copy()
        numeric_columns = data.select_dtypes(include=[np.number]).columns.tolist()
        
        if len(numeric_columns) < 2:
            st.error("Need at least 2 numeric parameters for comparison.")
            return
        
        col1, col2 = st.columns(2)
        
        with col1:
            x_param = st.selectbox("X Parameter", numeric_columns)
        
        with col2:
            y_param = st.selectbox("Y Parameter", [col for col in numeric_columns if col != x_param])
        
        if x_param and y_param:
            # Create scatter plot
            fig = px.scatter(
                data,
                x=x_param,
                y=y_param,
                title=f'{x_param} vs {y_param}',
                labels={x_param: x_param, y_param: y_param}
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Correlation
            correlation = data[x_param].corr(data[y_param])
            st.metric("Correlation", f"{correlation:.3f}")
    
    def render_statistical_analysis(self):
        """Render statistical analysis."""
        st.markdown("### 📊 Statistical Analysis")
        
        data = st.session_state.current_data.copy()
        numeric_columns = data.select_dtypes(include=[np.number]).columns
        
        if len(numeric_columns) == 0:
            st.error("No numeric data available for statistical analysis.")
            return
        
        # Summary statistics
        st.markdown("#### Summary Statistics")
        st.dataframe(data[numeric_columns].describe())
        
        # Distribution plots
        parameter = st.selectbox("Select Parameter for Distribution", numeric_columns, key="stat_param")
        
        if parameter:
            col1, col2 = st.columns(2)
            
            with col1:
                # Histogram
                fig_hist = px.histogram(
                    data,
                    x=parameter,
                    title=f'Distribution of {parameter}',
                    nbins=30
                )
                st.plotly_chart(fig_hist, use_container_width=True)
            
            with col2:
                # Box plot
                fig_box = px.box(
                    data,
                    y=parameter,
                    title=f'Box Plot of {parameter}'
                )
                st.plotly_chart(fig_box, use_container_width=True)
    
    def render_export_data(self):
        """Render the data export interface."""
        st.header("📤 Export Data")
        
        if st.session_state.current_data.empty:
            st.info("No data available for export. Please run a query first.")
            return
        
        st.markdown("### Export Options")
        
        col1, col2 = st.columns(2)
        
        with col1:
            export_format = st.selectbox(
                "Export Format",
                ["CSV", "Excel", "JSON", "Parquet", "NetCDF"]
            )
        
        with col2:
            include_metadata = st.checkbox("Include Metadata", value=True)
        
        # Export button
        if st.button("Export Data", type="primary"):
            self.export_data(export_format, include_metadata)
    
    def export_data(self, format: str, include_metadata: bool):
        """Export data in the specified format."""
        try:
            data = st.session_state.current_data
            
            if format == "CSV":
                csv = data.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name=f"argo_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
            
            elif format == "Excel":
                # Create Excel file in memory
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    data.to_excel(writer, sheet_name='ARGO_Data', index=False)
                    if include_metadata:
                        metadata_df = pd.DataFrame({
                            'Export_Date': [datetime.now()],
                            'Total_Records': [len(data)],
                            'Columns': [', '.join(data.columns)]
                        })
                        metadata_df.to_excel(writer, sheet_name='Metadata', index=False)
                
                st.download_button(
                    label="Download Excel",
                    data=output.getvalue(),
                    file_name=f"argo_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            
            elif format == "JSON":
                json_data = data.to_json(orient='records', indent=2)
                st.download_button(
                    label="Download JSON",
                    data=json_data,
                    file_name=f"argo_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json"
                )
            
            elif format == "Parquet":
                parquet_data = data.to_parquet(index=False)
                st.download_button(
                    label="Download Parquet",
                    data=parquet_data,
                    file_name=f"argo_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.parquet",
                    mime="application/octet-stream"
                )
            
            st.success(f"Data exported successfully in {format} format!")
            
        except Exception as e:
            st.error(f"Error exporting data: {e}")
    
    def render_system_status(self):
        """Render system status page."""
        st.header("⚙️ System Status")
        
        # Database status
        st.markdown("### Database Status")
        
        try:
            session = self.db_manager.get_session()
            from database.models import ARGOFloat, ARGOProfile, ARGOTrajectory
            
            # Get counts
            float_count = session.query(ARGOFloat).count()
            profile_count = session.query(ARGOProfile).count()
            trajectory_count = session.query(ARGOTrajectory).count()
            
            session.close()
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("ARGO Floats", float_count)
            with col2:
                st.metric("Profiles", profile_count)
            with col3:
                st.metric("Trajectories", trajectory_count)
            
            st.success("✅ Database connection successful")
            
        except Exception as e:
            st.error(f"❌ Database connection failed: {e}")
        
        # Vector database status
        st.markdown("### Vector Database Status")
        
        try:
            stats = st.session_state.vector_db.get_collection_stats()
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Float Embeddings", stats.get('float_embeddings', 0))
            with col2:
                st.metric("Profile Embeddings", stats.get('profile_embeddings', 0))
            with col3:
                st.metric("FAISS Vectors", stats.get('faiss_vectors', 0))
            
            st.success("✅ Vector database connection successful")
            
        except Exception as e:
            st.error(f"❌ Vector database connection failed: {e}")
        
        # LLM status
        st.markdown("### LLM Status")
        
        try:
            # Test LLM connection
            test_response = st.session_state.query_processor.llm.analyze_query("test")
            st.success("✅ LLM connection successful")
            
        except Exception as e:
            st.error(f"❌ LLM connection failed: {e}")
    
    def run(self):
        """Run the main dashboard."""
        self.render_header()
        
        # Setup database connections
        if not self.setup_database_connections():
            st.error("Failed to setup database connections. Please check your configuration.")
            return
        
        # Render sidebar and get selected page
        page = self.render_sidebar()
        
        # Render selected page
        if page == "Chat Interface":
            self.render_chat_interface()
        elif page == "Data Explorer":
            self.render_data_explorer()
        elif page == "Visualizations":
            self.render_visualizations()
        elif page == "Export Data":
            self.render_export_data()
        elif page == "System Status":
            self.render_system_status()


def main():
    """Main function to run the dashboard."""
    dashboard = ARGODashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
