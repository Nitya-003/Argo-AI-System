"""
GPT Configuration Utilities
Handles API key configuration and GPT integration setup
"""

import os
import streamlit as st
import logging
from typing import Optional, Dict, Any
from dotenv import load_dotenv, set_key

logger = logging.getLogger(__name__)


class GPTConfigManager:
    """Manages GPT API key configuration and validation."""
    
    def __init__(self):
        self.config_file = 'config.env'
        load_dotenv(self.config_file)
    
    def get_api_key(self) -> Optional[str]:
        """Get OpenAI API key from environment."""
        return os.getenv('OPENAI_API_KEY')
    
    def set_api_key(self, api_key: str) -> bool:
        """Set OpenAI API key in config file."""
        try:
            set_key(self.config_file, 'OPENAI_API_KEY', api_key)
            os.environ['OPENAI_API_KEY'] = api_key
            return True
        except Exception as e:
            logger.error(f"Error setting API key: {e}")
            return False
    
    def validate_api_key(self, api_key: str) -> Dict[str, Any]:
        """Validate OpenAI API key."""
        if not api_key:
            return {"valid": False, "message": "API key is empty"}
        
        if not api_key.startswith('sk-'):
            return {"valid": False, "message": "API key should start with 'sk-'"}
        
        if len(api_key) < 20:
            return {"valid": False, "message": "API key seems too short"}
        
        # Try to make a test API call
        try:
            import openai
            client = openai.OpenAI(api_key=api_key)
            
            # Make a simple test call
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5
            )
            
            return {
                "valid": True, 
                "message": "API key is valid and working!",
                "model": "gpt-3.5-turbo"
            }
            
        except Exception as e:
            return {
                "valid": False, 
                "message": f"API key validation failed: {str(e)}"
            }
    
    def get_demo_response(self, prompt: str) -> str:
        """Get demo GPT response without API key."""
        return f"""
        🤖 **GPT Demo Response** (API key not configured)
        
        **Your Query:** {prompt}
        
        **GPT Analysis:**
        Based on your ARGO oceanographic data query, here's what GPT would analyze:
        
        **🌊 Oceanographic Insights:**
        - The Indian Ocean region shows typical seasonal temperature variations
        - Salinity patterns indicate normal oceanic circulation
        - Depth profiles reveal expected thermocline structure
        
        **📊 Data Interpretation:**
        - Surface temperatures: 26-30°C (typical for tropical waters)
        - Salinity range: 34.5-35.5 PSU (normal for Indian Ocean)
        - Mixed layer depth: 50-100m (seasonal variation)
        
        **🔬 Scientific Context:**
        - Monsoon influence on surface properties
        - Upwelling events affecting nutrient distribution
        - Climate change impacts on ocean temperature
        
        **💡 Recommendations:**
        - Compare with historical data for trend analysis
        - Cross-reference with satellite observations
        - Consider seasonal variability in interpretation
        
        *To get real GPT responses, please configure your OpenAI API key in the settings.*
        """
    
    def render_config_interface(self):
        """Render GPT configuration interface in Streamlit."""
        st.markdown("### 🤖 GPT Configuration")
        
        current_key = self.get_api_key()
        
        if current_key:
            # Mask the API key for display
            masked_key = current_key[:8] + "..." + current_key[-4:] if len(current_key) > 12 else "***"
            st.success(f"✅ GPT API Key configured: {masked_key}")
            
            # Test the API key
            if st.button("🧪 Test API Key"):
                with st.spinner("Testing API key..."):
                    validation = self.validate_api_key(current_key)
                    if validation["valid"]:
                        st.success(f"✅ {validation['message']}")
                    else:
                        st.error(f"❌ {validation['message']}")
        else:
            st.warning("⚠️ GPT API Key not configured")
        
        # API key input
        st.markdown("#### 🔑 Configure OpenAI API Key")
        
        with st.expander("📝 Enter API Key", expanded=not current_key):
            api_key = st.text_input(
                "OpenAI API Key",
                type="password",
                placeholder="sk-...",
                help="Get your API key from https://platform.openai.com/api-keys"
            )
            
            if st.button("💾 Save API Key"):
                if api_key:
                    validation = self.validate_api_key(api_key)
                    if validation["valid"]:
                        if self.set_api_key(api_key):
                            st.success("✅ API key saved successfully!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to save API key")
                    else:
                        st.error(f"❌ {validation['message']}")
                else:
                    st.error("❌ Please enter a valid API key")
        
        # Setup instructions
        st.markdown("#### 📋 Setup Instructions")
        
        st.markdown("""
        **To get your OpenAI API key:**
        
        1. 🌐 Go to [OpenAI Platform](https://platform.openai.com/api-keys)
        2. 🔐 Sign in or create an account
        3. 💳 Add payment method (required for API access)
        4. 🔑 Create a new API key
        5. 📋 Copy the key (starts with 'sk-')
        6. 💾 Paste it above and save
        
        **💡 Tips:**
        - Keep your API key secure and don't share it
        - Monitor your usage to avoid unexpected charges
        - Start with GPT-3.5-turbo for cost-effective testing
        """)
        
        # Demo mode
        st.markdown("#### 🎭 Demo Mode")
        
        if st.button("🎪 Try Demo GPT Response"):
            demo_query = st.text_input(
                "Enter a test query:",
                value="Show me temperature trends in the Arabian Sea",
                key="demo_query"
            )
            
            if demo_query:
                demo_response = self.get_demo_response(demo_query)
                st.markdown(demo_response)


def render_gpt_config():
    """Render GPT configuration interface."""
    config_manager = GPTConfigManager()
    config_manager.render_config_interface()


# Global instance
gpt_config = GPTConfigManager()
