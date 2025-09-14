"""
Data Export Utilities for ARGO Data.

This module provides functionality to export ARGO data in various formats
including ASCII, NetCDF, CSV, Excel, and JSON.
"""

import os
import io
import json
import logging
from typing import Dict, List, Optional, Any, Union
import pandas as pd
import numpy as np
import xarray as xr
import netCDF4 as nc
from datetime import datetime
from pathlib import Path
import tempfile
import zipfile

logger = logging.getLogger(__name__)


class DataExporter:
    """Handles export of ARGO data in various formats."""
    
    def __init__(self, output_dir: str = "./data/exports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def export_to_csv(self, data: pd.DataFrame, filename: Optional[str] = None) -> str:
        """Export data to CSV format."""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"argo_data_{timestamp}.csv"
        
        filepath = self.output_dir / filename
        data.to_csv(filepath, index=False)
        logger.info(f"Data exported to CSV: {filepath}")
        return str(filepath)
    
    def export_to_excel(self, data: pd.DataFrame, filename: Optional[str] = None, 
                       include_metadata: bool = True) -> str:
        """Export data to Excel format with optional metadata."""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"argo_data_{timestamp}.xlsx"
        
        filepath = self.output_dir / filename
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Main data sheet
            data.to_excel(writer, sheet_name='ARGO_Data', index=False)
            
            # Metadata sheet
            if include_metadata:
                metadata = self._create_metadata_sheet(data)
                metadata.to_excel(writer, sheet_name='Metadata', index=False)
        
        logger.info(f"Data exported to Excel: {filepath}")
        return str(filepath)
    
    def export_to_json(self, data: pd.DataFrame, filename: Optional[str] = None) -> str:
        """Export data to JSON format."""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"argo_data_{timestamp}.json"
        
        filepath = self.output_dir / filename
        
        # Convert to records format for better JSON structure
        json_data = {
            'metadata': {
                'export_date': datetime.now().isoformat(),
                'total_records': len(data),
                'columns': list(data.columns),
                'data_source': 'ARGO AI System'
            },
            'data': data.to_dict('records')
        }
        
        with open(filepath, 'w') as f:
            json.dump(json_data, f, indent=2, default=str)
        
        logger.info(f"Data exported to JSON: {filepath}")
        return str(filepath)
    
    def export_to_parquet(self, data: pd.DataFrame, filename: Optional[str] = None) -> str:
        """Export data to Parquet format."""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"argo_data_{timestamp}.parquet"
        
        filepath = self.output_dir / filename
        data.to_parquet(filepath, index=False)
        logger.info(f"Data exported to Parquet: {filepath}")
        return str(filepath)
    
    def export_to_ascii(self, data: pd.DataFrame, filename: Optional[str] = None,
                       format_type: str = 'space_delimited') -> str:
        """Export data to ASCII format."""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"argo_data_{timestamp}.txt"
        
        filepath = self.output_dir / filename
        
        if format_type == 'space_delimited':
            # Space-delimited format
            data.to_csv(filepath, sep=' ', index=False, na_rep='NaN')
        elif format_type == 'tab_delimited':
            # Tab-delimited format
            data.to_csv(filepath, sep='\t', index=False, na_rep='NaN')
        elif format_type == 'comma_delimited':
            # Comma-delimited format
            data.to_csv(filepath, sep=',', index=False, na_rep='NaN')
        else:
            raise ValueError(f"Unsupported ASCII format: {format_type}")
        
        logger.info(f"Data exported to ASCII ({format_type}): {filepath}")
        return str(filepath)
    
    def export_to_netcdf(self, data: pd.DataFrame, filename: Optional[str] = None,
                        include_global_attributes: bool = True) -> str:
        """Export data to NetCDF format."""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"argo_data_{timestamp}.nc"
        
        filepath = self.output_dir / filename
        
        # Convert DataFrame to xarray Dataset
        ds = self._dataframe_to_xarray(data)
        
        # Add global attributes
        if include_global_attributes:
            ds.attrs.update(self._get_global_attributes())
        
        # Save to NetCDF
        ds.to_netcdf(filepath)
        
        logger.info(f"Data exported to NetCDF: {filepath}")
        return str(filepath)
    
    def export_to_zip(self, data: pd.DataFrame, formats: List[str] = ['csv', 'excel', 'json'],
                     zip_filename: Optional[str] = None) -> str:
        """Export data in multiple formats to a ZIP file."""
        if zip_filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            zip_filename = f"argo_data_export_{timestamp}.zip"
        
        zip_path = self.output_dir / zip_filename
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for format_type in formats:
                try:
                    if format_type == 'csv':
                        csv_path = self.export_to_csv(data, f"argo_data.{format_type}")
                        zipf.write(csv_path, f"argo_data.{format_type}")
                        os.remove(csv_path)  # Remove temporary file
                    
                    elif format_type == 'excel':
                        excel_path = self.export_to_excel(data, f"argo_data.{format_type}")
                        zipf.write(excel_path, f"argo_data.{format_type}")
                        os.remove(excel_path)  # Remove temporary file
                    
                    elif format_type == 'json':
                        json_path = self.export_to_json(data, f"argo_data.{format_type}")
                        zipf.write(json_path, f"argo_data.{format_type}")
                        os.remove(json_path)  # Remove temporary file
                    
                    elif format_type == 'ascii':
                        ascii_path = self.export_to_ascii(data, f"argo_data.txt")
                        zipf.write(ascii_path, f"argo_data.txt")
                        os.remove(ascii_path)  # Remove temporary file
                    
                    elif format_type == 'netcdf':
                        nc_path = self.export_to_netcdf(data, f"argo_data.nc")
                        zipf.write(nc_path, f"argo_data.nc")
                        os.remove(nc_path)  # Remove temporary file
                
                except Exception as e:
                    logger.error(f"Error exporting {format_type}: {e}")
                    continue
        
        logger.info(f"Data exported to ZIP: {zip_path}")
        return str(zip_path)
    
    def _dataframe_to_xarray(self, data: pd.DataFrame) -> xr.Dataset:
        """Convert pandas DataFrame to xarray Dataset."""
        # Create coordinate arrays
        coords = {}
        data_vars = {}
        
        # Handle time coordinates
        if 'juld' in data.columns:
            time_data = pd.to_datetime(data['juld'], errors='coerce')
            coords['time'] = time_data.dropna().unique()
        
        # Handle spatial coordinates
        if 'latitude' in data.columns and 'longitude' in data.columns:
            coords['latitude'] = data['latitude'].dropna().unique()
            coords['longitude'] = data['longitude'].dropna().unique()
        
        # Handle platform coordinates
        if 'platform_number' in data.columns:
            coords['platform'] = data['platform_number'].unique()
        
        # Handle depth coordinates
        if 'level' in data.columns:
            coords['level'] = data['level'].dropna().unique()
        elif 'pressure' in data.columns:
            coords['pressure'] = data['pressure'].dropna().unique()
        
        # Create data variables
        for col in data.columns:
            if col not in coords:
                # Determine dimensions based on available coordinates
                dims = []
                if 'time' in coords:
                    dims.append('time')
                if 'platform' in coords:
                    dims.append('platform')
                if 'level' in coords or 'pressure' in coords:
                    dims.append('level' if 'level' in coords else 'pressure')
                
                # Create data array
                if dims:
                    # Reshape data to match dimensions
                    data_array = self._reshape_data_for_xarray(data[col], coords, dims)
                    data_vars[col] = (dims, data_array)
                else:
                    # Scalar or 1D data
                    data_vars[col] = data[col].values
        
        return xr.Dataset(data_vars, coords=coords)
    
    def _reshape_data_for_xarray(self, data: pd.Series, coords: Dict, dims: List[str]) -> np.ndarray:
        """Reshape data to match xarray dimensions."""
        # This is a simplified reshaping - in practice, you might need more complex logic
        # depending on the data structure
        
        if len(dims) == 1:
            return data.values
        elif len(dims) == 2:
            # Reshape to 2D array
            size1 = len(coords[dims[0]])
            size2 = len(coords[dims[1]])
            return data.values[:size1*size2].reshape(size1, size2)
        else:
            # For higher dimensions, return as 1D for now
            return data.values
    
    def _create_metadata_sheet(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create metadata sheet for Excel export."""
        metadata = {
            'Field': [
                'Export Date',
                'Total Records',
                'Data Source',
                'Columns',
                'Date Range (if available)',
                'Geographic Range (if available)',
                'Parameter Range (if available)'
            ],
            'Value': [
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                len(data),
                'ARGO AI System',
                ', '.join(data.columns.tolist()),
                self._get_date_range(data),
                self._get_geographic_range(data),
                self._get_parameter_range(data)
            ]
        }
        
        return pd.DataFrame(metadata)
    
    def _get_date_range(self, data: pd.DataFrame) -> str:
        """Get date range from data."""
        if 'juld' in data.columns:
            try:
                dates = pd.to_datetime(data['juld'], errors='coerce').dropna()
                if not dates.empty:
                    return f"{dates.min().strftime('%Y-%m-%d')} to {dates.max().strftime('%Y-%m-%d')}"
            except:
                pass
        return 'N/A'
    
    def _get_geographic_range(self, data: pd.DataFrame) -> str:
        """Get geographic range from data."""
        lat_range = lon_range = 'N/A'
        
        if 'latitude' in data.columns:
            lat_data = data['latitude'].dropna()
            if not lat_data.empty:
                lat_range = f"{lat_data.min():.2f} to {lat_data.max():.2f}°N"
        
        if 'longitude' in data.columns:
            lon_data = data['longitude'].dropna()
            if not lon_data.empty:
                lon_range = f"{lon_data.min():.2f} to {lon_data.max():.2f}°E"
        
        return f"Lat: {lat_range}, Lon: {lon_range}"
    
    def _get_parameter_range(self, data: pd.DataFrame) -> str:
        """Get parameter range from data."""
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) == 0:
            return 'N/A'
        
        ranges = []
        for col in numeric_cols[:5]:  # Limit to first 5 numeric columns
            col_data = data[col].dropna()
            if not col_data.empty:
                ranges.append(f"{col}: {col_data.min():.2f} to {col_data.max():.2f}")
        
        return '; '.join(ranges)
    
    def _get_global_attributes(self) -> Dict[str, str]:
        """Get global attributes for NetCDF files."""
        return {
            'title': 'ARGO Float Data Export',
            'institution': 'ARGO AI System',
            'source': 'ARGO Global Data Repository',
            'history': f'Created by ARGO AI System on {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
            'references': 'https://argo.ucsd.edu/',
            'comment': 'Data exported from ARGO AI System for oceanographic analysis',
            'Conventions': 'CF-1.6',
            'featureType': 'timeSeriesProfile'
        }
    
    def get_export_formats(self) -> List[Dict[str, str]]:
        """Get list of available export formats."""
        return [
            {'format': 'CSV', 'description': 'Comma-separated values', 'extension': '.csv'},
            {'format': 'Excel', 'description': 'Microsoft Excel format', 'extension': '.xlsx'},
            {'format': 'JSON', 'description': 'JavaScript Object Notation', 'extension': '.json'},
            {'format': 'Parquet', 'description': 'Columnar storage format', 'extension': '.parquet'},
            {'format': 'ASCII', 'description': 'Text format (space/tab delimited)', 'extension': '.txt'},
            {'format': 'NetCDF', 'description': 'Network Common Data Format', 'extension': '.nc'},
            {'format': 'ZIP', 'description': 'Multiple formats in ZIP archive', 'extension': '.zip'}
        ]


class ARGODataDownloader:
    """Handles downloading ARGO data from official repositories."""
    
    def __init__(self):
        self.argo_ftp_host = "ftp.ifremer.fr"
        self.argo_ftp_path = "/ifremer/argo"
        self.argo_web_url = "https://data-argo.ifremer.fr/argo/"
        self.indian_argo_url = "https://incois.gov.in/OON/index.jsp"
    
    def get_available_data_sources(self) -> Dict[str, str]:
        """Get information about available data sources."""
        return {
            'ARGO Global FTP': f"ftp://{self.argo_ftp_host}{self.argo_ftp_path}",
            'ARGO Web Interface': self.argo_web_url,
            'Indian ARGO Project': self.indian_argo_url,
            'ARGO Metadata Index': f"{self.argo_web_url}ar_index_global_meta.txt"
        }
    
    def download_metadata_index(self, output_file: Optional[str] = None) -> str:
        """Download the global ARGO metadata index."""
        import requests
        
        if output_file is None:
            output_file = "./data/raw/ar_index_global_meta.txt"
        
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            response = requests.get(f"{self.argo_web_url}ar_index_global_meta.txt")
            response.raise_for_status()
            
            with open(output_path, 'w') as f:
                f.write(response.text)
            
            logger.info(f"Metadata index downloaded to: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error downloading metadata index: {e}")
            raise
    
    def get_indian_ocean_floats(self) -> List[str]:
        """Get list of ARGO floats in the Indian Ocean region."""
        # This would typically involve parsing the metadata index
        # and filtering for Indian Ocean coordinates
        indian_ocean_bounds = {
            'lat_min': -30, 'lat_max': 30,
            'lon_min': 20, 'lon_max': 120
        }
        
        # Placeholder - in practice, you would parse the metadata file
        return [
            "2900314", "2900315", "2900316",  # Example platform numbers
            "2900317", "2900318", "2900319"
        ]


if __name__ == "__main__":
    # Example usage
    exporter = DataExporter()
    
    # Create sample data
    sample_data = pd.DataFrame({
        'platform_number': ['2900314', '2900315', '2900316'],
        'latitude': [15.5, 16.2, 14.8],
        'longitude': [72.3, 73.1, 71.9],
        'temperature': [28.5, 27.8, 29.1],
        'salinity': [35.2, 35.4, 35.1],
        'pressure': [10.5, 15.2, 8.7]
    })
    
    # Export in different formats
    csv_file = exporter.export_to_csv(sample_data)
    excel_file = exporter.export_to_excel(sample_data)
    json_file = exporter.export_to_json(sample_data)
    ascii_file = exporter.export_to_ascii(sample_data)
    netcdf_file = exporter.export_to_netcdf(sample_data)
    
    print(f"Files exported:")
    print(f"CSV: {csv_file}")
    print(f"Excel: {excel_file}")
    print(f"JSON: {json_file}")
    print(f"ASCII: {ascii_file}")
    print(f"NetCDF: {netcdf_file}")
