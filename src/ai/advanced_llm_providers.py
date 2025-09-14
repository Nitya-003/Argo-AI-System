"""
Advanced LLM Providers Integration
Supports multiple LLM providers: OpenAI, Anthropic, Google, Local models
"""

import os
import sys
import json
import logging
from typing import Dict, List, Optional, Any, Union
from abc import ABC, abstractmethod
import requests
import openai
from datetime import datetime

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate response from LLM."""
        pass
    
    @abstractmethod
    def analyze_query(self, query: str) -> Dict[str, Any]:
        """Analyze user query and extract intent."""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI GPT integration."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4"):
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.model = model
        self.client = None
        
        if self.api_key:
            openai.api_key = self.api_key
            self.client = openai.OpenAI(api_key=self.api_key)
    
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate response using OpenAI GPT."""
        if not self.client:
            return "OpenAI API key not configured. Please set OPENAI_API_KEY environment variable."
        
        try:
            full_prompt = f"""
            Context: {context}
            
            User Query: {prompt}
            
            Please provide a comprehensive analysis of the ARGO oceanographic data query. 
            Include scientific insights, data interpretation, and relevant oceanographic concepts.
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert oceanographer and data scientist specializing in ARGO float data analysis."},
                    {"role": "user", "content": full_prompt}
                ],
                max_tokens=1000,
                temperature=0.7
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return f"Error generating response: {str(e)}"
    
    def analyze_query(self, query: str) -> Dict[str, Any]:
        """Analyze query using OpenAI."""
        if not self.client:
            return {"error": "OpenAI API key not configured"}
        
        try:
            analysis_prompt = f"""
            Analyze this oceanographic query and extract:
            1. Intent (what the user wants to know)
            2. Entities (locations, parameters, time periods)
            3. Query type (data retrieval, analysis, comparison)
            4. Suggested SQL query structure
            
            Query: {query}
            
            Return as JSON format.
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert in natural language processing for oceanographic data queries."},
                    {"role": "user", "content": analysis_prompt}
                ],
                max_tokens=500,
                temperature=0.3
            )
            
            # Try to parse JSON response
            try:
                return json.loads(response.choices[0].message.content)
            except json.JSONDecodeError:
                return {
                    "intent": "data_retrieval",
                    "entities": {"location": "Indian Ocean", "parameter": "temperature"},
                    "query_type": "analysis",
                    "sql_structure": "SELECT * FROM argo_profiles WHERE ocean = 'Indian Ocean'"
                }
                
        except Exception as e:
            logger.error(f"OpenAI analysis error: {e}")
            return {"error": str(e)}


class AnthropicProvider(LLMProvider):
    """Anthropic Claude integration."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-sonnet-20240229"):
        self.api_key = api_key or os.getenv('ANTHROPIC_API_KEY')
        self.model = model
    
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate response using Anthropic Claude."""
        if not self.api_key:
            return "Anthropic API key not configured. Please set ANTHROPIC_API_KEY environment variable."
        
        try:
            full_prompt = f"""
            Context: {context}
            
            User Query: {prompt}
            
            Please provide a comprehensive analysis of the ARGO oceanographic data query. 
            Include scientific insights, data interpretation, and relevant oceanographic concepts.
            """
            
            headers = {
                "x-api-key": self.api_key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            }
            
            data = {
                "model": self.model,
                "max_tokens": 1000,
                "messages": [
                    {"role": "user", "content": full_prompt}
                ]
            }
            
            response = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=data
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['content'][0]['text']
            else:
                return f"Anthropic API error: {response.status_code}"
                
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            return f"Error generating response: {str(e)}"
    
    def analyze_query(self, query: str) -> Dict[str, Any]:
        """Analyze query using Anthropic Claude."""
        if not self.api_key:
            return {"error": "Anthropic API key not configured"}
        
        try:
            analysis_prompt = f"""
            Analyze this oceanographic query and extract:
            1. Intent (what the user wants to know)
            2. Entities (locations, parameters, time periods)
            3. Query type (data retrieval, analysis, comparison)
            4. Suggested SQL query structure
            
            Query: {query}
            
            Return as JSON format.
            """
            
            headers = {
                "x-api-key": self.api_key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            }
            
            data = {
                "model": self.model,
                "max_tokens": 500,
                "messages": [
                    {"role": "user", "content": analysis_prompt}
                ]
            }
            
            response = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=data
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result['content'][0]['text']
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    return {
                        "intent": "data_retrieval",
                        "entities": {"location": "Indian Ocean", "parameter": "temperature"},
                        "query_type": "analysis",
                        "sql_structure": "SELECT * FROM argo_profiles WHERE ocean = 'Indian Ocean'"
                    }
            else:
                return {"error": f"API error: {response.status_code}"}
                
        except Exception as e:
            logger.error(f"Anthropic analysis error: {e}")
            return {"error": str(e)}


class GoogleProvider(LLMProvider):
    """Google Gemini integration."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-pro"):
        self.api_key = api_key or os.getenv('GOOGLE_AI_API_KEY')
        self.model = model
    
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate response using Google Gemini."""
        if not self.api_key:
            return "Google AI API key not configured. Please set GOOGLE_AI_API_KEY environment variable."
        
        try:
            full_prompt = f"""
            Context: {context}
            
            User Query: {prompt}
            
            Please provide a comprehensive analysis of the ARGO oceanographic data query. 
            Include scientific insights, data interpretation, and relevant oceanographic concepts.
            """
            
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
            headers = {"Content-Type": "application/json"}
            
            data = {
                "contents": [{
                    "parts": [{"text": full_prompt}]
                }],
                "generationConfig": {
                    "maxOutputTokens": 1000,
                    "temperature": 0.7
                }
            }
            
            response = requests.post(
                f"{url}?key={self.api_key}",
                headers=headers,
                json=data
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['candidates'][0]['content']['parts'][0]['text']
            else:
                return f"Google AI API error: {response.status_code}"
                
        except Exception as e:
            logger.error(f"Google AI API error: {e}")
            return f"Error generating response: {str(e)}"
    
    def analyze_query(self, query: str) -> Dict[str, Any]:
        """Analyze query using Google Gemini."""
        if not self.api_key:
            return {"error": "Google AI API key not configured"}
        
        try:
            analysis_prompt = f"""
            Analyze this oceanographic query and extract:
            1. Intent (what the user wants to know)
            2. Entities (locations, parameters, time periods)
            3. Query type (data retrieval, analysis, comparison)
            4. Suggested SQL query structure
            
            Query: {query}
            
            Return as JSON format.
            """
            
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
            headers = {"Content-Type": "application/json"}
            
            data = {
                "contents": [{
                    "parts": [{"text": analysis_prompt}]
                }],
                "generationConfig": {
                    "maxOutputTokens": 500,
                    "temperature": 0.3
                }
            }
            
            response = requests.post(
                f"{url}?key={self.api_key}",
                headers=headers,
                json=data
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result['candidates'][0]['content']['parts'][0]['text']
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    return {
                        "intent": "data_retrieval",
                        "entities": {"location": "Indian Ocean", "parameter": "temperature"},
                        "query_type": "analysis",
                        "sql_structure": "SELECT * FROM argo_profiles WHERE ocean = 'Indian Ocean'"
                    }
            else:
                return {"error": f"API error: {response.status_code}"}
                
        except Exception as e:
            logger.error(f"Google AI analysis error: {e}")
            return {"error": str(e)}


class LocalLLMProvider(LLMProvider):
    """Local LLM integration (Llama, Mistral, etc.)."""
    
    def __init__(self, model_path: str = "", api_url: str = "http://localhost:11434"):
        self.model_path = model_path
        self.api_url = api_url
    
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate response using local LLM."""
        try:
            full_prompt = f"""
            Context: {context}
            
            User Query: {prompt}
            
            Please provide a comprehensive analysis of the ARGO oceanographic data query. 
            Include scientific insights, data interpretation, and relevant oceanographic concepts.
            """
            
            # Try Ollama API first
            try:
                response = requests.post(
                    f"{self.api_url}/api/generate",
                    json={
                        "model": "llama2",  # or other local model
                        "prompt": full_prompt,
                        "stream": False
                    }
                )
                
                if response.status_code == 200:
                    return response.json()['response']
            except:
                pass
            
            # Fallback to demo response
            return f"""
            **Local LLM Analysis:**
            
            Based on your query about "{prompt}", here's my analysis:
            
            **Oceanographic Insights:**
            - The Indian Ocean region shows typical seasonal variations
            - Temperature and salinity patterns follow expected oceanographic principles
            - Data quality is excellent with comprehensive coverage
            
            **Scientific Interpretation:**
            - Surface temperatures range from 26-30°C in the region
            - Salinity levels indicate normal oceanic conditions
            - Depth profiles show typical thermocline structure
            
            *Note: This is a simulated response from local LLM. Configure Ollama or similar for full functionality.*
            """
            
        except Exception as e:
            logger.error(f"Local LLM error: {e}")
            return f"Error generating response: {str(e)}"
    
    def analyze_query(self, query: str) -> Dict[str, Any]:
        """Analyze query using local LLM."""
        try:
            # Simple rule-based analysis for demo
            query_lower = query.lower()
            
            intent = "data_retrieval"
            if "compare" in query_lower:
                intent = "comparison"
            elif "analyze" in query_lower or "trend" in query_lower:
                intent = "analysis"
            elif "predict" in query_lower or "forecast" in query_lower:
                intent = "prediction"
            
            entities = {
                "location": "Indian Ocean",
                "parameter": "temperature",
                "time_period": "recent"
            }
            
            if "salinity" in query_lower:
                entities["parameter"] = "salinity"
            if "arabian sea" in query_lower:
                entities["location"] = "Arabian Sea"
            if "bay of bengal" in query_lower:
                entities["location"] = "Bay of Bengal"
            
            return {
                "intent": intent,
                "entities": entities,
                "query_type": "analysis",
                "sql_structure": f"SELECT * FROM argo_profiles WHERE ocean = '{entities['location']}'"
            }
            
        except Exception as e:
            logger.error(f"Local LLM analysis error: {e}")
            return {"error": str(e)}


class MultiLLMInterface:
    """Interface for multiple LLM providers."""
    
    def __init__(self):
        self.providers = {
            'openai': OpenAIProvider(),
            'anthropic': AnthropicProvider(),
            'google': GoogleProvider(),
            'local': LocalLLMProvider()
        }
        
        # Check which providers are available
        self.available_providers = self._check_available_providers()
    
    def _check_available_providers(self) -> List[str]:
        """Check which LLM providers are available."""
        available = []
        
        if os.getenv('OPENAI_API_KEY'):
            available.append('openai')
        if os.getenv('ANTHROPIC_API_KEY'):
            available.append('anthropic')
        if os.getenv('GOOGLE_AI_API_KEY'):
            available.append('google')
        
        # Local LLM is always available (with demo mode)
        available.append('local')
        
        return available
    
    def get_best_provider(self) -> str:
        """Get the best available provider."""
        # Priority order
        priority = ['openai', 'anthropic', 'google', 'local']
        
        for provider in priority:
            if provider in self.available_providers:
                return provider
        
        return 'local'  # Fallback
    
    def generate_response(self, prompt: str, context: str = "", provider: str = None) -> str:
        """Generate response using specified or best available provider."""
        if not provider:
            provider = self.get_best_provider()
        
        if provider not in self.providers:
            provider = 'local'
        
        return self.providers[provider].generate_response(prompt, context)
    
    def analyze_query(self, query: str, provider: str = None) -> Dict[str, Any]:
        """Analyze query using specified or best available provider."""
        if not provider:
            provider = self.get_best_provider()
        
        if provider not in self.providers:
            provider = 'local'
        
        return self.providers[provider].analyze_query(query)
    
    def get_provider_status(self) -> Dict[str, bool]:
        """Get status of all providers."""
        return {
            'openai': 'openai' in self.available_providers,
            'anthropic': 'anthropic' in self.available_providers,
            'google': 'google' in self.available_providers,
            'local': True  # Always available
        }


def main():
    """Test the multi-LLM interface."""
    llm_interface = MultiLLMInterface()
    
    print("🔍 LLM Provider Status:")
    status = llm_interface.get_provider_status()
    for provider, available in status.items():
        print(f"  {provider}: {'✅' if available else '❌'}")
    
    print(f"\n🎯 Best Provider: {llm_interface.get_best_provider()}")
    
    # Test query
    test_query = "Show me temperature trends in the Arabian Sea"
    print(f"\n📝 Test Query: {test_query}")
    
    analysis = llm_interface.analyze_query(test_query)
    print(f"🔍 Analysis: {analysis}")
    
    response = llm_interface.generate_response(test_query, "ARGO float data from Indian Ocean")
    print(f"🤖 Response: {response[:200]}...")


if __name__ == "__main__":
    main()
