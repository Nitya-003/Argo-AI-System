"""
Enhanced Error Handling Utilities
Provides better error handling and user feedback
"""

import streamlit as st
import logging
import traceback
from typing import Optional, Callable, Any
from functools import wraps
import sys

logger = logging.getLogger(__name__)


class ErrorHandler:
    """Enhanced error handling for the ARGO AI System."""
    
    @staticmethod
    def handle_database_error(error: Exception, context: str = "") -> None:
        """Handle database-related errors with user-friendly messages."""
        error_msg = f"Database Error: {str(error)}"
        if context:
            error_msg = f"{context} - {error_msg}"
        
        logger.error(f"Database error: {error_msg}")
        logger.error(traceback.format_exc())
        
        st.error(f"""
        🗄️ **Database Connection Issue**
        
        {error_msg}
        
        **Possible Solutions:**
        - Check if PostgreSQL is running
        - Verify database credentials in `config.env`
        - Ensure database tables are created
        - Try refreshing the page
        
        *The system will continue in demo mode.*
        """)
    
    @staticmethod
    def handle_llm_error(error: Exception, provider: str = "Unknown") -> None:
        """Handle LLM-related errors with user-friendly messages."""
        error_msg = f"LLM Error ({provider}): {str(error)}"
        
        logger.error(f"LLM error: {error_msg}")
        logger.error(traceback.format_exc())
        
        st.warning(f"""
        🤖 **AI Provider Issue**
        
        {error_msg}
        
        **Possible Solutions:**
        - Check API key configuration
        - Verify internet connection
        - Try a different AI provider
        - Check API rate limits
        
        *Falling back to demo mode.*
        """)
    
    @staticmethod
    def handle_data_error(error: Exception, data_source: str = "Unknown") -> None:
        """Handle data-related errors with user-friendly messages."""
        error_msg = f"Data Error ({data_source}): {str(error)}"
        
        logger.error(f"Data error: {error_msg}")
        logger.error(traceback.format_exc())
        
        st.error(f"""
        📊 **Data Processing Issue**
        
        {error_msg}
        
        **Possible Solutions:**
        - Check data source connectivity
        - Verify data format and structure
        - Try refreshing the data
        - Contact system administrator
        
        *Using demo data as fallback.*
        """)
    
    @staticmethod
    def handle_visualization_error(error: Exception, chart_type: str = "Unknown") -> None:
        """Handle visualization-related errors."""
        error_msg = f"Visualization Error ({chart_type}): {str(error)}"
        
        logger.error(f"Visualization error: {error_msg}")
        logger.error(traceback.format_exc())
        
        st.warning(f"""
        📈 **Chart Rendering Issue**
        
        {error_msg}
        
        **Possible Solutions:**
        - Check data format
        - Try a different visualization type
        - Refresh the page
        - Reduce data size
        
        *Skipping this visualization.*
        """)
    
    @staticmethod
    def safe_execute(func: Callable, error_handler: Optional[Callable] = None, 
                    fallback_value: Any = None, context: str = "") -> Any:
        """Safely execute a function with error handling."""
        try:
            return func()
        except Exception as e:
            if error_handler:
                error_handler(e, context)
            else:
                logger.error(f"Unhandled error in {context}: {str(e)}")
                logger.error(traceback.format_exc())
                st.error(f"Error in {context}: {str(e)}")
            
            return fallback_value


def with_error_handling(error_handler: Optional[Callable] = None, 
                       fallback_value: Any = None, context: str = ""):
    """Decorator for error handling."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if error_handler:
                    error_handler(e, context)
                else:
                    logger.error(f"Error in {func.__name__}: {str(e)}")
                    logger.error(traceback.format_exc())
                    st.error(f"Error in {func.__name__}: {str(e)}")
                
                return fallback_value
        return wrapper
    return decorator


def show_system_status():
    """Show system status with error indicators."""
    st.markdown("### 🔧 System Status")
    
    # Check various system components
    status_items = []
    
    # Database status
    try:
        from database.models import DatabaseManager
        db = DatabaseManager()
        session = db.get_session()
        session.close()
        status_items.append(("🗄️ Database", "✅ Connected", "success"))
    except Exception as e:
        status_items.append(("🗄️ Database", "❌ Error", "error"))
    
    # LLM providers status
    try:
        from ai.advanced_llm_providers import MultiLLMInterface
        llm = MultiLLMInterface()
        available = llm.get_provider_status()
        active_providers = sum(1 for status in available.values() if status)
        status_items.append(("🤖 AI Providers", f"✅ {active_providers} Active", "success"))
    except Exception as e:
        status_items.append(("🤖 AI Providers", "❌ Error", "error"))
    
    # Data sources status
    try:
        from data_integration.real_argo_connector import RealARGOConnector
        connector = RealARGOConnector()
        status_items.append(("📡 Data Sources", "✅ Available", "success"))
    except Exception as e:
        status_items.append(("📡 Data Sources", "❌ Error", "error"))
    
    # Display status
    for name, status, type in status_items:
        if type == "success":
            st.success(f"{name}: {status}")
        elif type == "error":
            st.error(f"{name}: {status}")
        else:
            st.info(f"{name}: {status}")


# Global error handler instance
error_handler = ErrorHandler()
