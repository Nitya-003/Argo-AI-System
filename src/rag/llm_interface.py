"""
LLM Interface for ARGO data queries.

This module provides the interface to Large Language Models for processing
natural language queries and generating SQL queries and responses.
"""

import os
import json
import logging
from typing import Dict, List, Optional, Any, Tuple
import openai
from langchain.llms import OpenAI
from langchain.chat_models import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage, AIMessage
from langchain.prompts import PromptTemplate, ChatPromptTemplate
from langchain.chains import LLMChain
import pandas as pd
import numpy as np
from datetime import datetime

logger = logging.getLogger(__name__)


class ARGOLLMInterface:
    """Interface for LLM-based query processing and response generation."""
    
    def __init__(self, 
                 api_key: Optional[str] = None,
                 model_name: str = "gpt-4",
                 temperature: float = 0.1):
        
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.model_name = model_name
        self.temperature = temperature
        self.demo_mode = not bool(self.api_key)
        
        if not self.demo_mode:
            # Initialize OpenAI client
            openai.api_key = self.api_key
        
        # Initialize LangChain components
        if not self.demo_mode:
            self.llm = ChatOpenAI(
                openai_api_key=self.api_key,
                model_name=model_name,
                temperature=temperature
            )
        else:
            # Demo mode - use a mock LLM
            self.llm = None
        
        # Define system prompts
        self.system_prompts = {
            'sql_generation': self._get_sql_generation_prompt(),
            'query_analysis': self._get_query_analysis_prompt(),
            'response_generation': self._get_response_generation_prompt(),
            'data_interpretation': self._get_data_interpretation_prompt()
        }
    
    def _get_sql_generation_prompt(self) -> str:
        """Get the system prompt for SQL generation."""
        return """You are an expert SQL query generator for oceanographic ARGO float data. 

Database Schema:
- argo_floats: Contains float metadata (platform_number, latitude, longitude, ocean, juld, etc.)
- argo_profiles: Contains profile measurements (platform_number, cycle_number, level, pressure, temperature, salinity, etc.)
- argo_trajectories: Contains trajectory data (platform_number, cycle_number, latitude, longitude, juld)

Key Guidelines:
1. Always use proper SQL syntax for PostgreSQL
2. Use appropriate date functions for time-based queries
3. Handle NULL values properly
4. Use LIMIT for large result sets
5. Include relevant WHERE clauses for filtering
6. Use proper JOINs when combining tables
7. Consider spatial queries for location-based questions

Common Query Patterns:
- Location queries: Use latitude/longitude ranges
- Time queries: Use juld (Julian day) for date filtering
- Parameter queries: Filter by temperature, salinity, pressure ranges
- BGC queries: Use doxy, chla, nitrate, ph_in_situ_total columns

Generate clean, efficient SQL queries that answer the user's question accurately."""

    def _get_query_analysis_prompt(self) -> str:
        """Get the system prompt for query analysis."""
        return """You are an expert at analyzing natural language queries about oceanographic data.

Analyze the user's query and extract:
1. Intent: What does the user want to know?
2. Entities: What specific data, locations, time periods, or parameters are mentioned?
3. Constraints: What filters or conditions are specified?
4. Output format: What kind of response is expected?

Common intents:
- Data retrieval: "Show me...", "Find...", "Get..."
- Comparison: "Compare...", "Difference between..."
- Analysis: "What is the trend...", "How does... vary"
- Visualization: "Plot...", "Map...", "Graph..."

Common entities:
- Locations: Ocean names, coordinates, regions
- Time periods: Dates, months, years, seasons
- Parameters: Temperature, salinity, pressure, BGC parameters
- Floats: Platform numbers, specific floats

Provide a structured analysis of the query."""

    def _get_response_generation_prompt(self) -> str:
        """Get the system prompt for response generation."""
        return """You are an expert oceanographer and data analyst. Generate clear, informative responses about ARGO float data.

Guidelines:
1. Use scientific terminology appropriately
2. Provide context about oceanographic processes
3. Explain data quality and limitations
4. Suggest follow-up questions or analyses
5. Include relevant units and scales
6. Be concise but comprehensive
7. Use proper formatting for data presentation

When presenting results:
- Summarize key findings
- Highlight interesting patterns or anomalies
- Provide scientific interpretation
- Mention data quality considerations
- Suggest additional analyses if relevant"""

    def _get_data_interpretation_prompt(self) -> str:
        """Get the system prompt for data interpretation."""
        return """You are an expert oceanographer specializing in ARGO float data analysis.

Interpret the provided data and provide scientific insights about:
1. Oceanographic processes and phenomena
2. Seasonal and spatial variations
3. Data quality and reliability
4. Comparison with known oceanographic patterns
5. Potential implications for ocean science

Consider:
- Physical oceanography principles
- Regional oceanographic characteristics
- Seasonal cycles and variability
- Data quality flags and uncertainties
- Cross-parameter relationships

Provide scientifically accurate interpretations that help users understand the oceanographic significance of their data."""

    def analyze_query(self, user_query: str) -> Dict[str, Any]:
        """Analyze a natural language query to extract intent and entities."""
        try:
            if self.demo_mode:
                # Demo mode - return basic analysis
                return {
                    'intent': 'data_retrieval',
                    'entities': [],
                    'constraints': [],
                    'raw_analysis': f"Demo mode: Analyzing query '{user_query}'",
                    'demo_mode': True
                }
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_prompts['query_analysis']),
                ("human", f"Analyze this query: {user_query}")
            ])
            
            chain = LLMChain(llm=self.llm, prompt=prompt)
            response = chain.run(user_query=user_query)
            
            # Parse the response (assuming JSON format)
            try:
                analysis = json.loads(response)
            except json.JSONDecodeError:
                # If not JSON, create a structured response
                analysis = {
                    'intent': 'data_retrieval',
                    'entities': [],
                    'constraints': [],
                    'raw_analysis': response
                }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing query: {e}")
            return {
                'intent': 'data_retrieval',
                'entities': [],
                'constraints': [],
                'error': str(e)
            }
    
    def generate_sql_query(self, user_query: str, context: Optional[Dict] = None) -> str:
        """Generate SQL query from natural language."""
        try:
            if self.demo_mode:
                # Demo mode - generate simple SQL based on query keywords
                query_lower = user_query.lower()
                
                if 'indian ocean' in query_lower or 'ocean' in query_lower:
                    return "SELECT * FROM argo_floats WHERE ocean = 'Indian Ocean' LIMIT 10;"
                elif 'temperature' in query_lower:
                    return """
                    SELECT p.platform_number, f.latitude, f.longitude, f.ocean, p.temperature, p.pressure
                    FROM argo_profiles p 
                    JOIN argo_floats f ON p.platform_number = f.platform_number 
                    WHERE p.temperature IS NOT NULL AND f.ocean = 'Indian Ocean'
                    ORDER BY p.pressure DESC LIMIT 10;
                    """
                elif 'salinity' in query_lower:
                    return """
                    SELECT p.platform_number, f.latitude, f.longitude, f.ocean, p.salinity, p.pressure
                    FROM argo_profiles p 
                    JOIN argo_floats f ON p.platform_number = f.platform_number 
                    WHERE p.salinity IS NOT NULL AND f.ocean = 'Indian Ocean'
                    ORDER BY p.pressure DESC LIMIT 10;
                    """
                elif 'oxygen' in query_lower or 'doxy' in query_lower:
                    return """
                    SELECT p.platform_number, f.latitude, f.longitude, f.ocean, p.doxy, p.pressure
                    FROM argo_profiles p 
                    JOIN argo_floats f ON p.platform_number = f.platform_number 
                    WHERE p.doxy IS NOT NULL AND f.ocean = 'Indian Ocean'
                    ORDER BY p.pressure DESC LIMIT 10;
                    """
                elif 'platform' in query_lower:
                    return "SELECT * FROM argo_floats WHERE platform_number IS NOT NULL LIMIT 10;"
                elif 'march' in query_lower or '2023' in query_lower:
                    return "SELECT * FROM argo_floats WHERE juld IS NOT NULL LIMIT 10;"
                else:
                    return "SELECT * FROM argo_floats LIMIT 10;"
            
            # Add context if provided
            context_str = ""
            if context:
                context_str = f"\n\nContext: {json.dumps(context, indent=2)}"
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_prompts['sql_generation']),
                ("human", f"Generate a SQL query for: {user_query}{context_str}")
            ])
            
            chain = LLMChain(llm=self.llm, prompt=prompt)
            sql_query = chain.run(user_query=user_query, context=context_str)
            
            # Clean up the SQL query
            sql_query = sql_query.strip()
            if sql_query.startswith('```sql'):
                sql_query = sql_query[6:]
            if sql_query.endswith('```'):
                sql_query = sql_query[:-3]
            sql_query = sql_query.strip()
            
            return sql_query
            
        except Exception as e:
            logger.error(f"Error generating SQL query: {e}")
            return f"SELECT * FROM argo_floats LIMIT 10; -- Error: {str(e)}"
    
    def generate_response(self, user_query: str, data: pd.DataFrame, 
                         sql_query: str, context: Optional[Dict] = None) -> str:
        """Generate a natural language response from query results."""
        try:
            # Handle None data
            if data is None:
                data = pd.DataFrame()
            
            # Prepare data summary
            data_summary = self._summarize_data(data)
            
            if self.demo_mode:
                # Demo mode - return basic response
                return f"""Demo Mode Response:

**Query:** {user_query}
**SQL Query:** {sql_query}
**Results:** Found {len(data)} records

{data_summary}

*Note: This is a demo response. For full AI-powered analysis, please configure an OpenAI API key.*"""
            
            # Add context
            context_str = ""
            if context:
                context_str = f"\n\nAdditional Context: {json.dumps(context, indent=2)}"
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_prompts['response_generation']),
                ("human", f"""User Query: {user_query}
                
SQL Query Used: {sql_query}

Data Summary:
{data_summary}
{context_str}

Generate a comprehensive response explaining the results.""")
            ])
            
            chain = LLMChain(llm=self.llm, prompt=prompt)
            response = chain.run(
                user_query=user_query,
                sql_query=sql_query,
                data_summary=data_summary,
                context=context_str
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return f"I apologize, but I encountered an error while generating the response: {str(e)}"
    
    def interpret_data(self, data: pd.DataFrame, query_context: str) -> str:
        """Provide scientific interpretation of the data."""
        try:
            data_summary = self._summarize_data(data)
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_prompts['data_interpretation']),
                ("human", f"""Query Context: {query_context}

Data Summary:
{data_summary}

Provide scientific interpretation of this ARGO float data.""")
            ])
            
            chain = LLMChain(llm=self.llm, prompt=prompt)
            interpretation = chain.run(
                query_context=query_context,
                data_summary=data_summary
            )
            
            return interpretation
            
        except Exception as e:
            logger.error(f"Error interpreting data: {e}")
            return f"I encountered an error while interpreting the data: {str(e)}"
    
    def _summarize_data(self, data: pd.DataFrame) -> str:
        """Create a summary of the data for LLM processing."""
        if data.empty:
            return "No data found."
        
        summary_parts = []
        
        # Basic statistics
        summary_parts.append(f"Data shape: {data.shape[0]} rows, {data.shape[1]} columns")
        
        # Column information
        summary_parts.append(f"Columns: {', '.join(data.columns.tolist())}")
        
        # Numeric columns summary
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            summary_parts.append("\nNumeric columns summary:")
            for col in numeric_cols[:10]:  # Limit to first 10 numeric columns
                if col in data.columns:
                    col_data = data[col].dropna()
                    if len(col_data) > 0:
                        summary_parts.append(
                            f"  {col}: min={col_data.min():.3f}, max={col_data.max():.3f}, "
                            f"mean={col_data.mean():.3f}, std={col_data.std():.3f}"
                        )
        
        # Sample data
        summary_parts.append(f"\nSample data (first 3 rows):")
        sample_data = data.head(3).to_string()
        summary_parts.append(sample_data)
        
        return "\n".join(summary_parts)
    
    def suggest_follow_up_questions(self, user_query: str, data: pd.DataFrame) -> List[str]:
        """Suggest follow-up questions based on the query and results."""
        try:
            data_summary = self._summarize_data(data)
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", "You are an expert oceanographer. Based on the user's query and the data results, suggest 3-5 relevant follow-up questions that would help the user explore the data further."),
                ("human", f"""User Query: {user_query}

Data Summary:
{data_summary}

Suggest follow-up questions that would be valuable for further exploration.""")
            ])
            
            chain = LLMChain(llm=self.llm, prompt=prompt)
            suggestions = chain.run(user_query=user_query, data_summary=data_summary)
            
            # Parse suggestions (assuming they're in a list format)
            suggestions_list = []
            for line in suggestions.split('\n'):
                line = line.strip()
                if line and (line.startswith('-') or line.startswith('•') or line.startswith('1.') or line.startswith('2.') or line.startswith('3.')):
                    # Clean up the suggestion
                    suggestion = line.lstrip('-•123456789. ').strip()
                    if suggestion:
                        suggestions_list.append(suggestion)
            
            return suggestions_list[:5]  # Return up to 5 suggestions
            
        except Exception as e:
            logger.error(f"Error generating follow-up suggestions: {e}")
            return [
                "Would you like to see a time series of this data?",
                "Are you interested in comparing this with other regions?",
                "Would you like to analyze the data quality flags?"
            ]


class ARGOQueryProcessor:
    """Main query processor that coordinates LLM and database interactions."""
    
    def __init__(self, llm_interface: ARGOLLMInterface, db_manager, vector_db):
        self.llm = llm_interface
        self.db_manager = db_manager
        self.vector_db = vector_db
    
    def process_query(self, user_query: str) -> Dict[str, Any]:
        """Process a complete user query and return results."""
        try:
            # Step 1: Analyze the query
            analysis = self.llm.analyze_query(user_query)
            
            # Step 2: Search vector database for relevant context
            vector_results = self._search_vector_database(user_query)
            
            # Step 3: Generate SQL query
            context = {
                'analysis': analysis,
                'vector_results': vector_results[:3]  # Use top 3 results
            }
            sql_query = self.llm.generate_sql_query(user_query, context)
            
            # Step 4: Execute SQL query
            data = self._execute_sql_query(sql_query)
            
            # Step 5: Generate response
            response = self.llm.generate_response(user_query, data, sql_query, context)
            
            # Step 6: Provide interpretation
            interpretation = self.llm.interpret_data(data, user_query)
            
            # Step 7: Suggest follow-up questions
            follow_ups = self.llm.suggest_follow_up_questions(user_query, data)
            
            return {
                'user_query': user_query,
                'analysis': analysis,
                'sql_query': sql_query,
                'data': data,
                'response': response,
                'interpretation': interpretation,
                'follow_up_questions': follow_ups,
                'vector_context': vector_results[:3],
                'success': True
            }
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return {
                'user_query': user_query,
                'error': str(e),
                'success': False
            }
    
    def _search_vector_database(self, query: str) -> List[Dict]:
        """Search vector database for relevant context."""
        try:
            # Search both float and profile collections
            float_results = self.vector_db.search_floats(query, n_results=5)
            profile_results = self.vector_db.search_profiles(query, n_results=5)
            
            # Combine and rank results
            all_results = float_results + profile_results
            all_results.sort(key=lambda x: x.get('similarity_score', 0), reverse=True)
            
            return all_results
            
        except Exception as e:
            logger.error(f"Error searching vector database: {e}")
            return []
    
    def _execute_sql_query(self, sql_query: str) -> pd.DataFrame:
        """Execute SQL query and return results as DataFrame."""
        try:
            from sqlalchemy import text
            
            session = self.db_manager.get_session()
            
            # Execute query using text() for raw SQL
            result = session.execute(text(sql_query))
            
            # Convert to DataFrame
            if result.returns_rows:
                columns = result.keys()
                rows = result.fetchall()
                data = pd.DataFrame(rows, columns=columns)
            else:
                data = pd.DataFrame()
            
            session.close()
            return data
            
        except Exception as e:
            logger.error(f"Error executing SQL query: {e}")
            return pd.DataFrame()


if __name__ == "__main__":
    # Example usage
    llm_interface = ARGOLLMInterface()
    
    # Test query analysis
    analysis = llm_interface.analyze_query("Show me temperature profiles in the Arabian Sea")
    print("Query Analysis:", analysis)
    
    # Test SQL generation
    sql = llm_interface.generate_sql_query("Show me temperature profiles in the Arabian Sea")
    print("Generated SQL:", sql)
