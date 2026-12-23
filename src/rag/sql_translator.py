"""
Natural Language to SQL Query Translator for ARGO Data.

This module provides specialized functionality for translating natural language
queries about ARGO float data into SQL queries, with domain-specific knowledge
and validation.
"""

import re
import logging
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)


class ARGOSQLTranslator:
    """Translates natural language queries to SQL for ARGO data."""
    
    def __init__(self):
        # Define database schema information
        self.schema_info = {
            'argo_floats': {
                'columns': {
                    'platform_number': 'String - ARGO float platform number',
                    'latitude': 'Float - Latitude in degrees',
                    'longitude': 'Float - Longitude in degrees',
                    'ocean': 'String - Ocean name',
                    'juld': 'DateTime - Julian day of measurement',
                    'data_center': 'String - Data center responsible',
                    'profiler_type': 'String - Type of profiler',
                    'institution': 'String - Institution name',
                    'pi_name': 'String - Principal investigator name',
                    'position_qc': 'String - Position quality flag',
                    'wmo_platform_type': 'String - WMO platform type'
                },
                'description': 'Contains ARGO float metadata and basic information'
            },
            'argo_profiles': {
                'columns': {
                    'platform_number': 'String - ARGO float platform number',
                    'cycle_number': 'Integer - Profile cycle number',
                    'level': 'Integer - Depth level index',
                    'pressure': 'Float - Pressure in dbar',
                    'temperature': 'Float - Temperature in degrees Celsius',
                    'salinity': 'Float - Practical salinity',
                    'doxy': 'Float - Dissolved oxygen in micromol/kg',
                    'chla': 'Float - Chlorophyll-a in mg/m³',
                    'bbp700': 'Float - Backscattering at 700nm in m⁻¹',
                    'nitrate': 'Float - Nitrate concentration in micromol/kg',
                    'ph_in_situ_total': 'Float - pH in situ total scale'
                },
                'description': 'Contains ARGO profile measurements at different depths'
            },
            'argo_trajectories': {
                'columns': {
                    'platform_number': 'String - ARGO float platform number',
                    'cycle_number': 'Integer - Profile cycle number',
                    'latitude': 'Float - Latitude in degrees',
                    'longitude': 'Float - Longitude in degrees',
                    'juld': 'DateTime - Julian day of measurement',
                    'position_qc': 'String - Position quality flag'
                },
                'description': 'Contains ARGO float trajectory and position data'
            }
        }
        
        # Define common query patterns and their SQL templates
        self.query_templates = {
            'location_based': {
                'pattern': r'(show|find|get).*(?:in|near|around|within).*(?:arabian sea|bay of bengal|indian ocean|atlantic|pacific)',
                'template': self._location_based_template
            },
            'parameter_based': {
                'pattern': r'(temperature|salinity|pressure|oxygen|chlorophyll|nitrate|ph)',
                'template': self._parameter_based_template
            },
            'time_based': {
                'pattern': r'(march|april|may|june|july|august|september|october|november|december|january|february|2023|2024|last|recent)',
                'template': self._time_based_template
            },
            'comparison': {
                'pattern': r'(compare|difference|versus|vs|between)',
                'template': self._comparison_template
            },
            'statistical': {
                'pattern': r'(average|mean|maximum|minimum|max|min|trend|variation)',
                'template': self._statistical_template
            }
        }
        
        # Define ocean regions and their coordinates
        self.ocean_regions = {
            'arabian sea': {'lat_min': 5, 'lat_max': 25, 'lon_min': 60, 'lon_max': 80},
            'bay of bengal': {'lat_min': -10, 'lat_max': 10, 'lon_min': 80, 'lon_max': 100},
            'indian ocean': {'lat_min': -30, 'lat_max': 30, 'lon_min': 20, 'lon_max': 120},
            'eastern indian ocean': {'lat_min': -10, 'lat_max': 10, 'lon_min': 100, 'lon_max': 120},
            'western indian ocean': {'lat_min': -30, 'lat_max': 30, 'lon_min': 20, 'lon_max': 60},
            'atlantic ocean': {'lat_min': -60, 'lat_max': 60, 'lon_min': -60, 'lon_max': 20},
            'pacific ocean': {'lat_min': -60, 'lat_max': 60, 'lon_min': 120, 'lon_max': 240}
        }
        
        # Define parameter mappings
        self.parameter_mappings = {
            'temperature': 'temperature',
            'temp': 'temperature',
            'salinity': 'salinity',
            'salt': 'salinity',
            'pressure': 'pressure',
            'depth': 'pressure',
            'oxygen': 'doxy',
            'doxy': 'doxy',
            'chlorophyll': 'chla',
            'chla': 'chla',
            'nitrate': 'nitrate',
            'ph': 'ph_in_situ_total',
            'ph_in_situ_total': 'ph_in_situ_total'
        }
    
    def translate_query(self, natural_language_query: str) -> Dict[str, Any]:
        """Translate natural language query to SQL."""
        try:
            # Clean and normalize the query
            query = natural_language_query.lower().strip()
            
            # Analyze the query to determine intent and extract entities
            analysis = self._analyze_query(query)
            
            # Determine the best query template
            template_type = self._determine_template_type(query)
            
            # Generate SQL query
            sql_query = self._generate_sql_query(query, analysis, template_type)
            
            # Validate the SQL query
            validation = self._validate_sql_query(sql_query)
            
            return {
                'original_query': natural_language_query,
                'analysis': analysis,
                'template_type': template_type,
                'sql_query': sql_query,
                'validation': validation,
                'success': validation['is_valid']
            }
            
        except Exception as e:
            logger.error(f"Error translating query: {e}")
            return {
                'original_query': natural_language_query,
                'error': str(e),
                'success': False
            }
    
    def _analyze_query(self, query: str) -> Dict[str, Any]:
        """Analyze the natural language query to extract entities and intent."""
        analysis = {
            'intent': 'data_retrieval',
            'entities': [],
            'parameters': [],
            'locations': [],
            'time_constraints': [],
            'filters': [],
            'aggregations': []
        }
        
        # Extract parameters
        for param_name, db_column in self.parameter_mappings.items():
            if param_name in query:
                analysis['parameters'].append({
                    'name': param_name,
                    'column': db_column,
                    'context': self._extract_parameter_context(query, param_name)
                })
        
        # Extract locations
        for region_name, coords in self.ocean_regions.items():
            if region_name in query:
                analysis['locations'].append({
                    'name': region_name,
                    'coordinates': coords
                })
        
        # Extract time constraints
        time_patterns = {
            r'march 2023': {'month': 3, 'year': 2023},
            r'april 2023': {'month': 4, 'year': 2023},
            r'may 2023': {'month': 5, 'year': 2023},
            r'june 2023': {'month': 6, 'year': 2023},
            r'july 2023': {'month': 7, 'year': 2023},
            r'august 2023': {'month': 8, 'year': 2023},
            r'september 2023': {'month': 9, 'year': 2023},
            r'october 2023': {'month': 10, 'year': 2023},
            r'november 2023': {'month': 11, 'year': 2023},
            r'december 2023': {'month': 12, 'year': 2023},
            r'january 2024': {'month': 1, 'year': 2024},
            r'february 2024': {'month': 2, 'year': 2024},
            r'last 6 months': {'period': '6_months'},
            r'recent': {'period': 'recent'}
        }
        
        for pattern, time_info in time_patterns.items():
            if re.search(pattern, query):
                analysis['time_constraints'].append(time_info)
        
        # Extract aggregations
        if 'average' in query or 'mean' in query:
            analysis['aggregations'].append('AVG')
        if 'maximum' in query or 'max' in query:
            analysis['aggregations'].append('MAX')
        if 'minimum' in query or 'min' in query:
            analysis['aggregations'].append('MIN')
        if 'count' in query:
            analysis['aggregations'].append('COUNT')
        
        # Determine intent
        if 'compare' in query or 'versus' in query or 'vs' in query:
            analysis['intent'] = 'comparison'
        elif any(agg in query for agg in ['average', 'mean', 'maximum', 'minimum', 'trend']):
            analysis['intent'] = 'statistical_analysis'
        elif 'plot' in query or 'map' in query or 'visualize' in query:
            analysis['intent'] = 'visualization'
        else:
            analysis['intent'] = 'data_retrieval'
        
        return analysis
    
    def _determine_template_type(self, query: str) -> str:
        """Determine the best query template type based on the query."""
        for template_type, template_info in self.query_templates.items():
            if re.search(template_info['pattern'], query, re.IGNORECASE):
                return template_type
        
        return 'basic'
    
    def _generate_sql_query(self, query: str, analysis: Dict, template_type: str) -> str:
        """Generate SQL query based on analysis and template type."""
        if template_type in self.query_templates:
            template_func = self.query_templates[template_type]['template']
            return template_func(query, analysis)
        else:
            return self._basic_template(query, analysis)
    
    def _location_based_template(self, query: str, analysis: Dict) -> str:
        """Generate SQL for location-based queries."""
        sql_parts = ["SELECT af.platform_number, af.latitude, af.longitude, af.ocean, af.juld"]
        
        # Add parameter columns if mentioned
        if analysis['parameters']:
            param_columns = []
            for param in analysis['parameters']:
                param_columns.append(f"ap.{param['column']}")
            sql_parts[0] += ", " + ", ".join(param_columns)
            sql_parts.append("FROM argo_floats af")
            sql_parts.append("JOIN argo_profiles ap ON af.platform_number = ap.platform_number")
        else:
            sql_parts.append("FROM argo_floats af")
        
        # Add location filters
        where_conditions = []
        for location in analysis['locations']:
            coords = location['coordinates']
            where_conditions.append(
                f"(af.latitude BETWEEN {coords['lat_min']} AND {coords['lat_max']} "
                f"AND af.longitude BETWEEN {coords['lon_min']} AND {coords['lon_max']})"
            )
        
        if where_conditions:
            sql_parts.append("WHERE " + " OR ".join(where_conditions))
        
        # Add time constraints
        time_conditions = self._build_time_conditions(analysis['time_constraints'])
        if time_conditions:
            if where_conditions:
                sql_parts.append("AND " + time_conditions)
            else:
                sql_parts.append("WHERE " + time_conditions)
        
        sql_parts.append("ORDER BY af.juld DESC")
        sql_parts.append("LIMIT 1000")
        
        return " ".join(sql_parts)
    
    def _parameter_based_template(self, query: str, analysis: Dict) -> str:
        """Generate SQL for parameter-based queries."""
        if not analysis['parameters']:
            return "SELECT * FROM argo_profiles LIMIT 100"
        
        # Build SELECT clause
        select_columns = ["platform_number", "cycle_number", "level"]
        for param in analysis['parameters']:
            select_columns.append(param['column'])
        
        sql_parts = [f"SELECT {', '.join(select_columns)}"]
        sql_parts.append("FROM argo_profiles")
        
        # Add parameter-specific filters
        where_conditions = []
        for param in analysis['parameters']:
            context = param.get('context', {})
            if 'range' in context:
                range_info = context['range']
                where_conditions.append(
                    f"{param['column']} BETWEEN {range_info['min']} AND {range_info['max']}"
                )
            elif 'threshold' in context:
                threshold = context['threshold']
                where_conditions.append(f"{param['column']} > {threshold}")
        
        if where_conditions:
            sql_parts.append("WHERE " + " AND ".join(where_conditions))
        
        sql_parts.append("ORDER BY platform_number, cycle_number, level")
        sql_parts.append("LIMIT 1000")
        
        return " ".join(sql_parts)
    
    def _time_based_template(self, query: str, analysis: Dict) -> str:
        """Generate SQL for time-based queries."""
        sql_parts = ["SELECT af.platform_number, af.latitude, af.longitude, af.juld"]
        
        # Add parameter columns if mentioned
        if analysis['parameters']:
            param_columns = []
            for param in analysis['parameters']:
                param_columns.append(f"ap.{param['column']}")
            sql_parts[0] += ", " + ", ".join(param_columns)
            sql_parts.append("FROM argo_floats af")
            sql_parts.append("JOIN argo_profiles ap ON af.platform_number = ap.platform_number")
        else:
            sql_parts.append("FROM argo_floats af")
        
        # Add time conditions
        time_conditions = self._build_time_conditions(analysis['time_constraints'])
        if time_conditions:
            sql_parts.append("WHERE " + time_conditions)
        
        sql_parts.append("ORDER BY af.juld DESC")
        sql_parts.append("LIMIT 1000")
        
        return " ".join(sql_parts)
    
    def _comparison_template(self, query: str, analysis: Dict) -> str:
        """Generate SQL for comparison queries."""
        # This is a simplified comparison template
        # In practice, you might need more complex logic for different types of comparisons
        
        sql_parts = ["SELECT af.platform_number, af.latitude, af.longitude, af.ocean"]
        
        if analysis['parameters']:
            param_columns = []
            for param in analysis['parameters']:
                param_columns.append(f"AVG(ap.{param['column']}) as avg_{param['column']}")
            sql_parts[0] += ", " + ", ".join(param_columns)
            sql_parts.append("FROM argo_floats af")
            sql_parts.append("JOIN argo_profiles ap ON af.platform_number = ap.platform_number")
        else:
            sql_parts.append("FROM argo_floats af")
        
        # Add location filters
        where_conditions = []
        for location in analysis['locations']:
            coords = location['coordinates']
            where_conditions.append(
                f"(af.latitude BETWEEN {coords['lat_min']} AND {coords['lat_max']} "
                f"AND af.longitude BETWEEN {coords['lon_min']} AND {coords['lon_max']})"
            )
        
        if where_conditions:
            sql_parts.append("WHERE " + " OR ".join(where_conditions))
        
        sql_parts.append("GROUP BY af.platform_number, af.latitude, af.longitude, af.ocean")
        sql_parts.append("ORDER BY af.platform_number")
        sql_parts.append("LIMIT 100")
        
        return " ".join(sql_parts)
    
    def _statistical_template(self, query: str, analysis: Dict) -> str:
        """Generate SQL for statistical queries."""
        sql_parts = []
        
        if analysis['parameters']:
            # Build aggregation functions
            agg_functions = []
            for param in analysis['parameters']:
                for agg in analysis['aggregations']:
                    agg_functions.append(f"{agg}({param['column']}) as {agg.lower()}_{param['column']}")
            
            sql_parts.append(f"SELECT {', '.join(agg_functions)}")
            sql_parts.append("FROM argo_profiles")
            
            # Add filters
            where_conditions = []
            for param in analysis['parameters']:
                where_conditions.append(f"{param['column']} IS NOT NULL")
            
            if where_conditions:
                sql_parts.append("WHERE " + " AND ".join(where_conditions))
        else:
            sql_parts.append("SELECT COUNT(*) as total_profiles")
            sql_parts.append("FROM argo_profiles")
        
        return " ".join(sql_parts)
    
    def _basic_template(self, query: str, analysis: Dict) -> str:
        """Generate basic SQL query."""
        return """
        SELECT af.platform_number, af.latitude, af.longitude, af.ocean, af.juld,
               ap.temperature, ap.salinity, ap.pressure
        FROM argo_floats af
        LEFT JOIN argo_profiles ap ON af.platform_number = ap.platform_number
        ORDER BY af.juld DESC
        LIMIT 100
        """
    
    def _extract_parameter_context(self, query: str, param_name: str) -> Dict:
        """Extract context around a parameter mention."""
        context = {}
        
        # Look for ranges (e.g., "temperature between 20 and 30")
        range_pattern = rf"{param_name}.*?(\d+(?:\.\d+)?).*?(\d+(?:\.\d+)?)"
        range_match = re.search(range_pattern, query)
        if range_match:
            context['range'] = {
                'min': float(range_match.group(1)),
                'max': float(range_match.group(2))
            }
        
        # Look for thresholds (e.g., "temperature above 25")
        threshold_pattern = rf"{param_name}.*?(above|below|greater than|less than).*?(\d+(?:\.\d+)?)"
        threshold_match = re.search(threshold_pattern, query)
        if threshold_match:
            operator = threshold_match.group(1)
            value = float(threshold_match.group(2))
            context['threshold'] = value
            context['operator'] = operator
        
        return context
    
    def _build_time_conditions(self, time_constraints: List[Dict]) -> str:
        """Build SQL time conditions from time constraints."""
        conditions = []
        
        for constraint in time_constraints:
            if 'month' in constraint and 'year' in constraint:
                # Specific month/year
                month = constraint['month']
                year = constraint['year']
                conditions.append(f"EXTRACT(MONTH FROM juld) = {month} AND EXTRACT(YEAR FROM juld) = {year}")
            elif 'period' in constraint:
                if constraint['period'] == '6_months':
                    # Last 6 months
                    six_months_ago = datetime.now() - timedelta(days=180)
                    conditions.append(f"juld >= '{six_months_ago.strftime('%Y-%m-%d')}'")
                elif constraint['period'] == 'recent':
                    # Last 30 days
                    thirty_days_ago = datetime.now() - timedelta(days=30)
                    conditions.append(f"juld >= '{thirty_days_ago.strftime('%Y-%m-%d')}'")
        
        return " AND ".join(conditions) if conditions else ""
    
    def _validate_sql_query(self, sql_query: str) -> Dict[str, Any]:
        """Validate the generated SQL query."""
        validation = {
            'is_valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Basic SQL syntax checks
        if not sql_query.strip():
            validation['is_valid'] = False
            validation['errors'].append("Empty SQL query")
            return validation
        
        # Check for basic SQL keywords
        required_keywords = ['SELECT', 'FROM']
        for keyword in required_keywords:
            if keyword not in sql_query.upper():
                validation['is_valid'] = False
                validation['errors'].append(f"Missing required keyword: {keyword}")
        
        # Check for potentially dangerous operations
        dangerous_keywords = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE']
        for keyword in dangerous_keywords:
            if keyword in sql_query.upper():
                validation['warnings'].append(f"Query contains potentially dangerous operation: {keyword}")
        
        # Check for reasonable LIMIT
        if 'LIMIT' in sql_query.upper():
            limit_match = re.search(r'LIMIT\s+(\d+)', sql_query.upper())
            if limit_match:
                limit_value = int(limit_match.group(1))
                if limit_value > 10000:
                    validation['warnings'].append(f"Large LIMIT value: {limit_value}")
        
        return validation


if __name__ == "__main__":
    # Example usage
    translator = ARGOSQLTranslator()
    
    # Test queries
    test_queries = [
        "Show me temperature profiles in the Arabian Sea",
        "Find salinity data in March 2023",
        "Compare BGC parameters in the Bay of Bengal",
        "What is the average temperature in the Indian Ocean?",
        "Show me recent data from ARGO floats"
    ]
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        result = translator.translate_query(query)
        print(f"SQL: {result['sql_query']}")
        print(f"Valid: {result['success']}")
        if result.get('validation', {}).get('warnings'):
            print(f"Warnings: {result['validation']['warnings']}")
