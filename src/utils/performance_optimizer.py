"""
Performance Optimization Utilities
Optimizes dashboard performance and caching
"""

import streamlit as st
import pandas as pd
import numpy as np
from functools import lru_cache
import time
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class PerformanceOptimizer:
    """Optimizes dashboard performance with caching and optimization."""
    
    def __init__(self):
        self.cache_ttl = 300  # 5 minutes cache TTL
    
    @lru_cache(maxsize=128)
    def cached_data_processing(self, data_hash: str, operation: str) -> Any:
        """Cache expensive data processing operations."""
        # This is a placeholder - actual caching would be implemented here
        return None
    
    def optimize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Optimize DataFrame for better performance."""
        if df.empty:
            return df
        
        # Convert object columns to category if they have few unique values
        for col in df.select_dtypes(include=['object']).columns:
            if df[col].nunique() / len(df) < 0.5:  # Less than 50% unique values
                df[col] = df[col].astype('category')
        
        # Optimize numeric columns
        for col in df.select_dtypes(include=[np.number]).columns:
            if df[col].dtype == 'float64':
                # Try to downcast to float32 if possible
                if df[col].min() >= np.finfo(np.float32).min and df[col].max() <= np.finfo(np.float32).max:
                    df[col] = df[col].astype('float32')
            elif df[col].dtype == 'int64':
                # Try to downcast to smaller int types
                if df[col].min() >= np.iinfo(np.int32).min and df[col].max() <= np.iinfo(np.int32).max:
                    df[col] = df[col].astype('int32')
        
        return df
    
    def get_cached_data(self, key: str, data_func, *args, **kwargs) -> Any:
        """Get cached data or compute and cache it."""
        if key in st.session_state:
            cached_data, timestamp = st.session_state[key]
            if time.time() - timestamp < self.cache_ttl:
                return cached_data
        
        # Compute new data
        data = data_func(*args, **kwargs)
        
        # Cache the data
        st.session_state[key] = (data, time.time())
        
        return data
    
    def optimize_plotly_figure(self, fig) -> Any:
        """Optimize Plotly figures for better performance."""
        # Reduce data points for large datasets
        if hasattr(fig, 'data') and len(fig.data) > 0:
            for trace in fig.data:
                if hasattr(trace, 'x') and len(trace.x) > 1000:
                    # Sample data for better performance
                    indices = np.linspace(0, len(trace.x)-1, 1000, dtype=int)
                    trace.x = [trace.x[i] for i in indices]
                    if hasattr(trace, 'y'):
                        trace.y = [trace.y[i] for i in indices]
        
        return fig
    
    def batch_process_data(self, data_list: list, batch_size: int = 100) -> list:
        """Process data in batches to avoid memory issues."""
        results = []
        for i in range(0, len(data_list), batch_size):
            batch = data_list[i:i + batch_size]
            # Process batch here
            results.extend(batch)
        return results


# Global performance optimizer instance
performance_optimizer = PerformanceOptimizer()


def optimize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Optimize DataFrame for better performance."""
    return performance_optimizer.optimize_dataframe(df)


def get_cached_data(key: str, data_func, *args, **kwargs) -> Any:
    """Get cached data or compute and cache it."""
    return performance_optimizer.get_cached_data(key, data_func, *args, **kwargs)


def optimize_plotly_figure(fig) -> Any:
    """Optimize Plotly figures for better performance."""
    return performance_optimizer.optimize_plotly_figure(fig)
