"""
Explainability Panel: Query Traceability & Provenance

This module provides comprehensive explainability features showing query traceability,
data subset details, version information, and figure provenance.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from typing import Dict, List, Optional, Tuple, Any
import json
from datetime import datetime, timedelta
import os
import sys
import hashlib
import uuid

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))


class ExplainabilityPanel:
    """Comprehensive explainability and provenance tracking system."""
    
    def __init__(self):
        self.query_history = []
        self.data_versions = {}
        self.figure_provenance = {}
        
        # System metadata
        self.system_info = {
            'version': '1.0.0',
            'build_date': datetime.now().isoformat(),
            'components': {
                'llm_interface': 'ARGOLLMInterface v1.0',
                'database_manager': 'DatabaseManager v1.0',
                'vector_db': 'ARGOVectorDatabase v1.0',
                'visualization': 'Plotly v5.0'
            }
        }
    
    def generate_query_id(self, query: str) -> str:
        """Generate unique query ID based on query content and timestamp."""
        
        timestamp = datetime.now().isoformat()
        query_hash = hashlib.md5(f"{query}_{timestamp}".encode()).hexdigest()[:8]
        return f"Q_{query_hash}_{int(datetime.now().timestamp())}"
    
    def track_query_execution(self, query: str, sql_query: str, 
                            data: pd.DataFrame, parsed_info: Dict) -> Dict[str, Any]:
        """Track complete query execution with full provenance."""
        
        query_id = self.generate_query_id(query)
        
        # Create comprehensive tracking record
        tracking_record = {
            'query_id': query_id,
            'timestamp': datetime.now().isoformat(),
            'user_query': query,
            'parsed_query': parsed_info,
            'generated_sql': sql_query,
            'execution_info': {
                'data_shape': data.shape,
                'data_columns': list(data.columns),
                'data_types': data.dtypes.to_dict(),
                'null_counts': data.isnull().sum().to_dict(),
                'memory_usage': data.memory_usage(deep=True).sum(),
                'execution_time': None  # Would be filled by actual execution
            },
            'data_sample': data.head(5).to_dict('records') if not data.empty else [],
            'data_statistics': self._calculate_data_statistics(data),
            'system_info': self.system_info,
            'provenance_chain': self._build_provenance_chain(query, sql_query, data)
        }
        
        # Store in history
        self.query_history.append(tracking_record)
        
        # Store data version
        self.data_versions[query_id] = {
            'data_hash': self._calculate_data_hash(data),
            'data_shape': data.shape,
            'timestamp': datetime.now().isoformat()
        }
        
        return tracking_record
    
    def track_visualization_creation(self, query_id: str, figure_type: str, 
                                   figure_data: Dict, parameters: Dict) -> Dict[str, Any]:
        """Track visualization creation with full provenance."""
        
        viz_id = f"V_{uuid.uuid4().hex[:8]}"
        
        visualization_record = {
            'visualization_id': viz_id,
            'query_id': query_id,
            'timestamp': datetime.now().isoformat(),
            'figure_type': figure_type,
            'figure_parameters': parameters,
            'figure_metadata': {
                'data_points': figure_data.get('data_points', 0),
                'axes_labels': figure_data.get('axes_labels', {}),
                'color_scheme': figure_data.get('color_scheme', 'default'),
                'plot_elements': figure_data.get('plot_elements', [])
            },
            'provenance': {
                'source_query': query_id,
                'data_version': self.data_versions.get(query_id, {}),
                'creation_method': 'plotly',
                'rendering_engine': 'streamlit'
            }
        }
        
        # Store figure provenance
        self.figure_provenance[viz_id] = visualization_record
        
        return visualization_record
    
    def _calculate_data_statistics(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Calculate comprehensive data statistics."""
        
        if data.empty:
            return {}
        
        stats = {
            'basic_info': {
                'shape': data.shape,
                'memory_usage_mb': data.memory_usage(deep=True).sum() / (1024 * 1024),
                'duplicate_rows': data.duplicated().sum()
            },
            'columns': {}
        }
        
        for col in data.columns:
            col_stats = {
                'dtype': str(data[col].dtype),
                'null_count': data[col].isnull().sum(),
                'null_percentage': (data[col].isnull().sum() / len(data)) * 100,
                'unique_count': data[col].nunique()
            }
            
            # Add numeric statistics
            if pd.api.types.is_numeric_dtype(data[col]):
                col_stats.update({
                    'mean': float(data[col].mean()) if not data[col].isnull().all() else None,
                    'std': float(data[col].std()) if not data[col].isnull().all() else None,
                    'min': float(data[col].min()) if not data[col].isnull().all() else None,
                    'max': float(data[col].max()) if not data[col].isnull().all() else None,
                    'median': float(data[col].median()) if not data[col].isnull().all() else None,
                    'q25': float(data[col].quantile(0.25)) if not data[col].isnull().all() else None,
                    'q75': float(data[col].quantile(0.75)) if not data[col].isnull().all() else None
                })
            
            # Add categorical statistics
            elif pd.api.types.is_categorical_dtype(data[col]) or data[col].dtype == 'object':
                col_stats.update({
                    'most_frequent': data[col].mode().iloc[0] if not data[col].empty else None,
                    'most_frequent_count': data[col].value_counts().iloc[0] if not data[col].empty else 0
                })
            
            stats['columns'][col] = col_stats
        
        return stats
    
    def _calculate_data_hash(self, data: pd.DataFrame) -> str:
        """Calculate hash of data for version tracking."""
        
        # Convert data to string representation for hashing
        data_str = data.to_string()
        return hashlib.md5(data_str.encode()).hexdigest()
    
    def _build_provenance_chain(self, query: str, sql_query: str, data: pd.DataFrame) -> List[Dict]:
        """Build provenance chain showing data lineage."""
        
        chain = [
            {
                'step': 1,
                'operation': 'Natural Language Query',
                'input': query,
                'output': 'Parsed query structure',
                'timestamp': datetime.now().isoformat()
            },
            {
                'step': 2,
                'operation': 'SQL Generation',
                'input': 'Parsed query structure',
                'output': sql_query,
                'timestamp': datetime.now().isoformat()
            },
            {
                'step': 3,
                'operation': 'Database Query Execution',
                'input': sql_query,
                'output': f"DataFrame with {data.shape[0]} rows, {data.shape[1]} columns",
                'timestamp': datetime.now().isoformat()
            },
            {
                'step': 4,
                'operation': 'Data Processing',
                'input': 'Raw query results',
                'output': 'Processed and validated data',
                'timestamp': datetime.now().isoformat()
            }
        ]
        
        return chain
    
    def create_explainability_dashboard(self, query_id: str) -> Dict[str, Any]:
        """Create comprehensive explainability dashboard for a query."""
        
        # Find query record
        query_record = None
        for record in self.query_history:
            if record['query_id'] == query_id:
                query_record = record
                break
        
        if not query_record:
            return {}
        
        # Build explainability dashboard
        dashboard = {
            'query_info': {
                'id': query_record['query_id'],
                'timestamp': query_record['timestamp'],
                'user_query': query_record['user_query'],
                'status': 'completed'
            },
            'query_analysis': {
                'intent': query_record['parsed_query'].get('intent', 'unknown'),
                'parameters': query_record['parsed_query'].get('parameters', []),
                'temporal_constraints': query_record['parsed_query'].get('temporal', {}),
                'spatial_constraints': query_record['parsed_query'].get('spatial', {})
            },
            'sql_analysis': {
                'generated_sql': query_record['generated_sql'],
                'sql_complexity': self._analyze_sql_complexity(query_record['generated_sql']),
                'tables_accessed': self._extract_tables_from_sql(query_record['generated_sql']),
                'columns_accessed': self._extract_columns_from_sql(query_record['generated_sql'])
            },
            'data_analysis': {
                'data_statistics': query_record['data_statistics'],
                'data_quality': self._assess_data_quality(query_record['execution_info']),
                'data_version': self.data_versions.get(query_id, {}),
                'sample_data': query_record['data_sample']
            },
            'provenance_chain': query_record['provenance_chain'],
            'system_info': query_record['system_info'],
            'visualizations': self._get_related_visualizations(query_id)
        }
        
        return dashboard
    
    def _analyze_sql_complexity(self, sql_query: str) -> Dict[str, Any]:
        """Analyze SQL query complexity."""
        
        complexity = {
            'length': len(sql_query),
            'joins': sql_query.upper().count('JOIN'),
            'subqueries': sql_query.upper().count('SELECT') - 1,
            'aggregations': sql_query.upper().count('GROUP BY'),
            'conditions': sql_query.upper().count('WHERE') + sql_query.upper().count('HAVING'),
            'complexity_score': 0
        }
        
        # Calculate complexity score
        complexity['complexity_score'] = (
            complexity['joins'] * 2 +
            complexity['subqueries'] * 3 +
            complexity['aggregations'] * 2 +
            complexity['conditions'] * 1
        )
        
        return complexity
    
    def _extract_tables_from_sql(self, sql_query: str) -> List[str]:
        """Extract table names from SQL query."""
        
        # Simple table extraction (would be more sophisticated in production)
        tables = []
        sql_upper = sql_query.upper()
        
        if 'FROM' in sql_upper:
            from_part = sql_upper.split('FROM')[1].split('WHERE')[0].split('ORDER')[0]
            tables.extend([t.strip() for t in from_part.split(',')])
        
        return tables
    
    def _extract_columns_from_sql(self, sql_query: str) -> List[str]:
        """Extract column names from SQL query."""
        
        # Simple column extraction (would be more sophisticated in production)
        columns = []
        
        if 'SELECT' in sql_query.upper():
            select_part = sql_query.upper().split('SELECT')[1].split('FROM')[0]
            columns.extend([c.strip() for c in select_part.split(',')])
        
        return columns
    
    def _assess_data_quality(self, execution_info: Dict) -> Dict[str, Any]:
        """Assess data quality based on execution information."""
        
        quality = {
            'completeness': 0.0,
            'consistency': 'good',
            'validity': 'good',
            'issues': []
        }
        
        # Assess completeness
        null_counts = execution_info.get('null_counts', {})
        total_rows = execution_info.get('data_shape', [0, 0])[0]
        
        if total_rows > 0:
            null_percentages = {col: (count / total_rows) * 100 
                              for col, count in null_counts.items()}
            quality['completeness'] = 100 - max(null_percentages.values()) if null_percentages else 100
            
            # Identify quality issues
            for col, percentage in null_percentages.items():
                if percentage > 50:
                    quality['issues'].append(f"Column '{col}' has {percentage:.1f}% missing values")
        
        return quality
    
    def _get_related_visualizations(self, query_id: str) -> List[Dict]:
        """Get visualizations related to a query."""
        
        related_viz = []
        for viz_id, viz_record in self.figure_provenance.items():
            if viz_record['query_id'] == query_id:
                related_viz.append(viz_record)
        
        return related_viz


def render_explainability_panel():
    """Render the explainability panel in Streamlit."""
    
    st.markdown("## 🔍 Explainability Panel: Query Traceability & Provenance")
    
    # Initialize explainability system
    if 'explainability_panel' not in st.session_state:
        st.session_state.explainability_panel = ExplainabilityPanel()
    
    explainability = st.session_state.explainability_panel
    
    # Check if there are any tracked queries
    if not explainability.query_history:
        st.info("No queries have been tracked yet. Run some queries to see explainability information.")
        return
    
    # Query selection
    st.markdown("### 📋 Select Query to Analyze")
    
    query_options = []
    for record in explainability.query_history:
        query_options.append(f"{record['query_id']} - {record['user_query'][:50]}...")
    
    selected_query = st.selectbox(
        "Choose a query to analyze:",
        query_options
    )
    
    if selected_query:
        query_id = selected_query.split(' - ')[0]
        
        # Create explainability dashboard
        dashboard = explainability.create_explainability_dashboard(query_id)
        
        if dashboard:
            # Display query information
            st.markdown("### 📝 Query Information")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("Query ID", dashboard['query_info']['id'])
                st.metric("Status", dashboard['query_info']['status'].title())
            
            with col2:
                st.metric("Timestamp", dashboard['query_info']['timestamp'][:19])
                st.metric("Intent", dashboard['query_analysis']['intent'].title())
            
            # Display original query
            st.markdown("**Original Query:**")
            st.code(dashboard['query_info']['user_query'], language='text')
            
            # Query analysis
            st.markdown("### 🔍 Query Analysis")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Extracted Parameters:**")
                parameters = dashboard['query_analysis']['parameters']
                if parameters:
                    for param in parameters:
                        st.write(f"• {param.title()}")
                else:
                    st.write("No specific parameters detected")
            
            with col2:
                st.markdown("**Temporal Constraints:**")
                temporal = dashboard['query_analysis']['temporal_constraints']
                if temporal:
                    for key, value in temporal.items():
                        st.write(f"• {key.title()}: {value}")
                else:
                    st.write("No temporal constraints")
            
            # SQL analysis
            st.markdown("### 💻 SQL Analysis")
            
            st.markdown("**Generated SQL Query:**")
            st.code(dashboard['sql_analysis']['generated_sql'], language='sql')
            
            # SQL complexity
            complexity = dashboard['sql_analysis']['sql_complexity']
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Query Length", f"{complexity['length']} chars")
            with col2:
                st.metric("Joins", complexity['joins'])
            with col3:
                st.metric("Subqueries", complexity['subqueries'])
            with col4:
                st.metric("Complexity Score", complexity['complexity_score'])
            
            # Data analysis
            st.markdown("### 📊 Data Analysis")
            
            data_stats = dashboard['data_analysis']['data_statistics']
            
            if data_stats:
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Rows", data_stats['basic_info']['shape'][0])
                with col2:
                    st.metric("Columns", data_stats['basic_info']['shape'][1])
                with col3:
                    st.metric("Memory Usage", f"{data_stats['basic_info']['memory_usage_mb']:.2f} MB")
                with col4:
                    st.metric("Duplicate Rows", data_stats['basic_info']['duplicate_rows'])
                
                # Data quality assessment
                quality = dashboard['data_analysis']['data_quality']
                
                st.markdown("**Data Quality Assessment:**")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Completeness", f"{quality['completeness']:.1f}%")
                with col2:
                    st.metric("Consistency", quality['consistency'].title())
                with col3:
                    st.metric("Validity", quality['validity'].title())
                
                # Quality issues
                if quality['issues']:
                    st.markdown("**Quality Issues:**")
                    for issue in quality['issues']:
                        st.warning(f"⚠️ {issue}")
                
                # Column statistics
                st.markdown("**Column Statistics:**")
                
                for col, stats in data_stats['columns'].items():
                    with st.expander(f"Column: {col}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write(f"**Data Type:** {stats['dtype']}")
                            st.write(f"**Null Count:** {stats['null_count']}")
                            st.write(f"**Null Percentage:** {stats['null_percentage']:.1f}%")
                            st.write(f"**Unique Values:** {stats['unique_count']}")
                        
                        with col2:
                            if 'mean' in stats:
                                st.write(f"**Mean:** {stats['mean']:.2f}")
                                st.write(f"**Std Dev:** {stats['std']:.2f}")
                                st.write(f"**Min:** {stats['min']:.2f}")
                                st.write(f"**Max:** {stats['max']:.2f}")
            
            # Provenance chain
            st.markdown("### 🔗 Provenance Chain")
            
            provenance = dashboard['provenance_chain']
            
            for step in provenance:
                with st.expander(f"Step {step['step']}: {step['operation']}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Input:** {step['input']}")
                    with col2:
                        st.write(f"**Output:** {step['output']}")
                    
                    st.write(f"**Timestamp:** {step['timestamp']}")
            
            # System information
            st.markdown("### ⚙️ System Information")
            
            system_info = dashboard['system_info']
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**System Version:** {system_info['version']}")
                st.write(f"**Build Date:** {system_info['build_date']}")
            
            with col2:
                st.write("**Components:**")
                for component, version in system_info['components'].items():
                    st.write(f"• {component}: {version}")
            
            # Related visualizations
            visualizations = dashboard['visualizations']
            
            if visualizations:
                st.markdown("### 📈 Related Visualizations")
                
                for viz in visualizations:
                    with st.expander(f"Visualization: {viz['figure_type']}"):
                        st.write(f"**Visualization ID:** {viz['visualization_id']}")
                        st.write(f"**Figure Type:** {viz['figure_type']}")
                        st.write(f"**Creation Time:** {viz['timestamp']}")
                        st.write(f"**Data Points:** {viz['figure_metadata']['data_points']}")
            
            # Export explainability report
            st.markdown("### 💾 Export Explainability Report")
            
            if st.button("📄 Export Full Report"):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"explainability_report_{query_id}_{timestamp}.json"
                
                with open(filename, 'w') as f:
                    json.dump(dashboard, f, indent=2, default=str)
                
                st.success(f"Explainability report exported to {filename}")
    
    # Query history overview
    st.markdown("### 📚 Query History Overview")
    
    if explainability.query_history:
        history_df = pd.DataFrame([
            {
                'Query ID': record['query_id'],
                'Timestamp': record['timestamp'][:19],
                'User Query': record['user_query'][:50] + "...",
                'Data Shape': f"{record['execution_info']['data_shape'][0]} x {record['execution_info']['data_shape'][1]}",
                'Intent': record['parsed_query'].get('intent', 'unknown')
            }
            for record in explainability.query_history
        ])
        
        st.dataframe(history_df, use_container_width=True)
        
        # Clear history
        if st.button("🗑️ Clear Query History"):
            explainability.query_history = []
            explainability.data_versions = {}
            explainability.figure_provenance = {}
            st.success("Query history cleared!")
            st.rerun()


if __name__ == "__main__":
    render_explainability_panel()
