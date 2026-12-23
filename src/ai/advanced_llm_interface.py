"""
Advanced Multi-LLM Interface for ARGO AI System

This module provides support for multiple LLM providers, specialized AI agents,
and advanced AI capabilities for oceanographic data analysis.
"""

import os
import json
import logging
from typing import Dict, List, Optional, Any, Union
from abc import ABC, abstractmethod
from datetime import datetime
import pandas as pd
import numpy as np

# LLM Provider Imports
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
    LOCAL_LLM_AVAILABLE = True
except ImportError:
    LOCAL_LLM_AVAILABLE = False

try:
    import google.generativeai as genai
    GOOGLE_AI_AVAILABLE = True
except ImportError:
    GOOGLE_AI_AVAILABLE = False

from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

logger = logging.getLogger(__name__)


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    def __init__(self, model_name: str, api_key: Optional[str] = None):
        self.model_name = model_name
        self.api_key = api_key
        
    @abstractmethod
    def generate_response(self, prompt: str, context: Optional[Dict] = None) -> str:
        """Generate response from the LLM."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider is available."""
        pass


class OpenAIProvider(BaseLLMProvider):
    """OpenAI GPT models provider."""
    
    def __init__(self, model_name: str = "gpt-4", api_key: Optional[str] = None):
        super().__init__(model_name, api_key)
        if self.api_key:
            openai.api_key = self.api_key
        
    def generate_response(self, prompt: str, context: Optional[Dict] = None) -> str:
        """Generate response using OpenAI API."""
        try:
            if context:
                system_prompt = f"Context: {json.dumps(context, indent=2)}\n\n"
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ]
            else:
                messages = [{"role": "user", "content": prompt}]
            
            response = openai.ChatCompletion.create(
                model=self.model_name,
                messages=messages,
                max_tokens=1000,
                temperature=0.1
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return f"Error: {str(e)}"
    
    def is_available(self) -> bool:
        return OPENAI_AVAILABLE and bool(self.api_key)


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude models provider."""
    
    def __init__(self, model_name: str = "claude-3-sonnet-20240229", api_key: Optional[str] = None):
        super().__init__(model_name, api_key)
        if self.api_key:
            self.client = anthropic.Anthropic(api_key=self.api_key)
        
    def generate_response(self, prompt: str, context: Optional[Dict] = None) -> str:
        """Generate response using Anthropic API."""
        try:
            if context:
                system_prompt = f"Context: {json.dumps(context, indent=2)}\n\n"
            else:
                system_prompt = ""
            
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=1000,
                temperature=0.1,
                system=system_prompt,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.content[0].text
            
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            return f"Error: {str(e)}"
    
    def is_available(self) -> bool:
        return ANTHROPIC_AVAILABLE and bool(self.api_key)


class GoogleAIProvider(BaseLLMProvider):
    """Google AI Gemini models provider."""
    
    def __init__(self, model_name: str = "gemini-pro", api_key: Optional[str] = None):
        super().__init__(model_name, api_key)
        if self.api_key:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel(self.model_name)
        
    def generate_response(self, prompt: str, context: Optional[Dict] = None) -> str:
        """Generate response using Google AI API."""
        try:
            if context:
                full_prompt = f"Context: {json.dumps(context, indent=2)}\n\nPrompt: {prompt}"
            else:
                full_prompt = prompt
            
            response = self.model.generate_content(full_prompt)
            return response.text
            
        except Exception as e:
            logger.error(f"Google AI API error: {e}")
            return f"Error: {str(e)}"
    
    def is_available(self) -> bool:
        return GOOGLE_AI_AVAILABLE and bool(self.api_key)


class LocalLLMProvider(BaseLLMProvider):
    """Local LLM provider using Hugging Face transformers."""
    
    def __init__(self, model_name: str = "microsoft/DialoGPT-medium", api_key: Optional[str] = None):
        super().__init__(model_name, api_key)
        self.tokenizer = None
        self.model = None
        self._model_loaded = False
        # Don't load model automatically to avoid segmentation fault
        # self._load_model()
        
    def _load_model(self):
        """Load the local model."""
        try:
            if self._model_loaded:
                return
            logger.info("Loading local LLM model...")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForCausalLM.from_pretrained(self.model_name)
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            self._model_loaded = True
            logger.info("Local LLM model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load local model: {e}")
            self._model_loaded = False
    
    def generate_response(self, prompt: str, context: Optional[Dict] = None) -> str:
        """Generate response using local model."""
        try:
            # Only load model when actually needed
            if not self._model_loaded:
                self._load_model()
            
            if not self.model or not self.tokenizer:
                return "Local model not available - using fallback response"
            
            if context:
                full_prompt = f"Context: {json.dumps(context, indent=2)}\n\nPrompt: {prompt}"
            else:
                full_prompt = prompt
            
            inputs = self.tokenizer.encode(full_prompt, return_tensors='pt')
            outputs = self.model.generate(
                inputs,
                max_length=inputs.shape[1] + 100,
                num_return_sequences=1,
                temperature=0.7,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return response[len(full_prompt):].strip()
            
        except Exception as e:
            logger.error(f"Local LLM error: {e}")
            # Return a fallback response instead of error
            return f"Local AI Response (Demo): Based on your query '{prompt}', here's a simulated oceanographic analysis response. This would normally be generated by the local AI model, but it's currently unavailable."
    
    def is_available(self) -> bool:
        # Return True but don't actually load the model until needed
        return LOCAL_LLM_AVAILABLE


class MultiLLMInterface:
    """Interface for managing multiple LLM providers."""
    
    def __init__(self):
        self.providers = {}
        self._initialize_providers()
    
    def _initialize_providers(self):
        """Initialize available LLM providers."""
        # OpenAI
        openai_key = os.getenv('OPENAI_API_KEY')
        if openai_key:
            self.providers['openai'] = OpenAIProvider(api_key=openai_key)
        
        # Anthropic
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        if anthropic_key:
            self.providers['anthropic'] = AnthropicProvider(api_key=anthropic_key)
        
        # Google AI
        google_key = os.getenv('GOOGLE_AI_API_KEY')
        if google_key:
            self.providers['google'] = GoogleAIProvider(api_key=google_key)
        
        # Local LLM (always try to load)
        self.providers['local'] = LocalLLMProvider()
    
    def get_available_providers(self) -> List[str]:
        """Get list of available providers."""
        return [name for name, provider in self.providers.items() if provider.is_available()]
    
    def generate_response(self, prompt: str, provider: str = None, context: Optional[Dict] = None) -> str:
        """Generate response using specified provider or best available."""
        if provider and provider in self.providers:
            if self.providers[provider].is_available():
                return self.providers[provider].generate_response(prompt, context)
        
        # Try providers in order of preference
        for provider_name in ['openai', 'anthropic', 'google', 'local']:
            if provider_name in self.providers and self.providers[provider_name].is_available():
                return self.providers[provider_name].generate_response(prompt, context)
        
        return "No LLM providers available"


class OceanDataAnalyst:
    """Specialized AI agent for oceanographic data analysis."""
    
    def __init__(self, llm_interface: MultiLLMInterface):
        self.llm = llm_interface
        
    def analyze_ocean_trends(self, data: pd.DataFrame) -> str:
        """Analyze oceanographic trends in the data."""
        prompt = f"""
        As an oceanographic data analyst, analyze the following ARGO float data:
        
        Data Summary:
        - Shape: {data.shape}
        - Columns: {list(data.columns)}
        - Numeric columns: {data.select_dtypes(include=[np.number]).columns.tolist()}
        
        Sample data:
        {data.head().to_string()}
        
        Please provide:
        1. Key oceanographic insights
        2. Notable patterns or trends
        3. Data quality assessment
        4. Scientific significance
        5. Recommendations for further analysis
        """
        
        return self.llm.generate_response(prompt, provider='openai')
    
    def predict_ocean_conditions(self, data: pd.DataFrame, region: str = "Indian Ocean") -> str:
        """Predict future ocean conditions based on historical data."""
        prompt = f"""
        As an ocean prediction specialist, analyze this ARGO data from {region}:
        
        {data.describe().to_string()}
        
        Based on this data, provide:
        1. Seasonal patterns observed
        2. Temperature and salinity trends
        3. Predictions for next 3 months
        4. Climate change implications
        5. Confidence levels in predictions
        """
        
        return self.llm.generate_response(prompt, provider='anthropic')
    
    def generate_ocean_report(self, data: pd.DataFrame) -> str:
        """Generate comprehensive oceanographic report."""
        prompt = f"""
        Generate a professional oceanographic report based on this ARGO data:
        
        Dataset: {data.shape[0]} profiles from {data.shape[1]} parameters
        Location: {data.get('ocean', 'Unknown').iloc[0] if 'ocean' in data.columns else 'Unknown'}
        
        Data Overview:
        {data.describe().to_string()}
        
        Include:
        1. Executive Summary
        2. Data Overview
        3. Oceanographic Conditions
        4. Key Findings
        5. Scientific Conclusions
        6. Recommendations
        """
        
        return self.llm.generate_response(prompt, provider='google')


class ARGOQueryAssistant:
    """AI assistant specialized in ARGO data queries."""
    
    def __init__(self, llm_interface: MultiLLMInterface):
        self.llm = llm_interface
    
    def suggest_queries(self, user_input: str, data_context: Optional[Dict] = None) -> List[str]:
        """Suggest related queries based on user input."""
        prompt = f"""
        User asked: "{user_input}"
        
        Suggest 5 related ARGO data queries that would be interesting to explore:
        1. Temperature-related queries
        2. Salinity-related queries  
        3. Location-based queries
        4. Time-series analysis
        5. Statistical analysis
        
        Make them specific and actionable for oceanographic research.
        """
        
        response = self.llm.generate_response(prompt, provider='openai')
        
        # Parse response into list
        queries = []
        for line in response.split('\n'):
            if line.strip() and (line.strip().startswith(('1.', '2.', '3.', '4.', '5.')) or 
                               line.strip().startswith(('-', '•', '*'))):
                queries.append(line.strip())
        
        return queries[:5] if queries else [
            "Show me temperature trends in the Arabian Sea",
            "Compare salinity levels across different regions",
            "Find ARGO floats near specific coordinates",
            "Analyze seasonal variations in ocean parameters",
            "What are the statistical summaries of the data?"
        ]
    
    def explain_ocean_concepts(self, concept: str) -> str:
        """Explain oceanographic concepts in simple terms."""
        prompt = f"""
        Explain the oceanographic concept "{concept}" in simple, accessible terms:
        
        Include:
        1. What it is
        2. Why it's important for ocean research
        3. How ARGO floats measure it
        4. Typical values and ranges
        5. Environmental significance
        """
        
        return self.llm.generate_response(prompt, provider='anthropic')


class OceanForecaster:
    """AI-powered ocean forecasting agent."""
    
    def __init__(self, llm_interface: MultiLLMInterface):
        self.llm = llm_interface
    
    def forecast_sea_surface_temperature(self, data: pd.DataFrame, days_ahead: int = 30) -> str:
        """Forecast sea surface temperature trends."""
        prompt = f"""
        As an ocean forecaster, predict sea surface temperature trends for the next {days_ahead} days:
        
        Historical data:
        {data[['temperature', 'date']].head(10).to_string() if 'temperature' in data.columns else 'No temperature data'}
        
        Provide:
        1. Temperature trend forecast
        2. Confidence intervals
        3. Seasonal factors
        4. Potential anomalies
        5. Regional variations
        """
        
        return self.llm.generate_response(prompt, provider='openai')
    
    def predict_storm_conditions(self, data: pd.DataFrame) -> str:
        """Predict storm formation conditions."""
        prompt = f"""
        Analyze ocean conditions for potential storm formation:
        
        Data: {data.describe().to_string()}
        
        Assess:
        1. Sea surface temperature anomalies
        2. Ocean heat content
        3. Salinity patterns
        4. Storm formation probability
        5. Seasonal risk factors
        """
        
        return self.llm.generate_response(prompt, provider='anthropic')


class ClimateChangeAnalyzer:
    """AI agent for climate change analysis in ocean data."""
    
    def __init__(self, llm_interface: MultiLLMInterface):
        self.llm = llm_interface
    
    def analyze_climate_trends(self, data: pd.DataFrame) -> str:
        """Analyze climate change trends in ocean data."""
        prompt = f"""
        Analyze climate change indicators in this ARGO ocean data:
        
        {data.describe().to_string()}
        
        Focus on:
        1. Long-term temperature trends
        2. Ocean acidification indicators
        3. Sea level rise implications
        4. Carbon cycle impacts
        5. Climate change attribution
        """
        
        return self.llm.generate_response(prompt, provider='google')
    
    def assess_ocean_health(self, data: pd.DataFrame) -> str:
        """Assess overall ocean health based on ARGO data."""
        prompt = f"""
        Assess ocean health based on ARGO measurements:
        
        Data summary: {data.shape}
        Parameters: {list(data.columns)}
        
        Evaluate:
        1. Water quality indicators
        2. Ecosystem health
        3. Biodiversity impacts
        4. Pollution levels
        5. Conservation priorities
        """
        
        return self.llm.generate_response(prompt, provider='openai')


class AdvancedARGORAG:
    """Advanced RAG system with multiple AI agents."""
    
    def __init__(self):
        self.llm_interface = MultiLLMInterface()
        self.analyst = OceanDataAnalyst(self.llm_interface)
        self.assistant = ARGOQueryAssistant(self.llm_interface)
        self.forecaster = OceanForecaster(self.llm_interface)
        self.climate_analyzer = ClimateChangeAnalyzer(self.llm_interface)
    
    def process_complex_query(self, query: str, data: pd.DataFrame) -> Dict[str, Any]:
        """Process complex queries using multiple AI agents."""
        results = {
            'query': query,
            'timestamp': datetime.now().isoformat(),
            'analysis': {},
            'suggestions': [],
            'forecast': None,
            'climate_assessment': None
        }
        
        try:
            # Basic analysis
            results['analysis']['ocean_trends'] = self.analyst.analyze_ocean_trends(data)
            results['analysis']['ocean_report'] = self.analyst.generate_ocean_report(data)
            
            # Query suggestions
            results['suggestions'] = self.assistant.suggest_queries(query)
            
            # Forecasting (if temperature data available)
            if 'temperature' in data.columns:
                results['forecast'] = self.forecaster.forecast_sea_surface_temperature(data)
            
            # Climate analysis
            results['climate_assessment'] = self.climate_analyzer.analyze_climate_trends(data)
            
            # Overall summary
            results['summary'] = self._generate_summary(results)
            
        except Exception as e:
            logger.error(f"Error in complex query processing: {e}")
            results['error'] = str(e)
        
        return results
    
    def _generate_summary(self, results: Dict[str, Any]) -> str:
        """Generate overall summary of analysis results."""
        prompt = f"""
        Generate a comprehensive summary of this ARGO data analysis:
        
        Ocean Trends: {results['analysis'].get('ocean_trends', 'N/A')}
        Forecast: {results['forecast'] or 'N/A'}
        Climate Assessment: {results['climate_assessment'] or 'N/A'}
        
        Provide a 3-paragraph executive summary highlighting the most important findings.
        """
        
        return self.llm_interface.generate_response(prompt, provider='openai')


# Factory function to create the advanced RAG system
def create_advanced_argo_rag() -> AdvancedARGORAG:
    """Create and return an advanced ARGO RAG system."""
    return AdvancedARGORAG()


if __name__ == "__main__":
    # Test the advanced LLM interface
    rag = create_advanced_argo_rag()
    
    print("🤖 Advanced ARGO AI System")
    print("=" * 50)
    print(f"Available LLM Providers: {rag.llm_interface.get_available_providers()}")
    
    # Test with sample data
    sample_data = pd.DataFrame({
        'temperature': [28.5, 27.8, 29.1, 26.9, 30.2],
        'salinity': [35.2, 35.4, 35.1, 35.6, 34.8],
        'ocean': ['Indian Ocean'] * 5
    })
    
    # Test query
    query = "Analyze ocean conditions in the Indian Ocean"
    results = rag.process_complex_query(query, sample_data)
    
    print(f"\nQuery: {query}")
    print(f"Analysis: {results['analysis']['ocean_trends'][:200]}...")
    print(f"Suggestions: {len(results['suggestions'])} query suggestions generated")
