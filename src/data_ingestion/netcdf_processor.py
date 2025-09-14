"""
ARGO NetCDF Data Processor

This module handles the ingestion and processing of ARGO NetCDF files,
converting them into structured formats suitable for database storage.
"""

import os
import logging
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
import xarray as xr
import netCDF4 as nc
from pathlib import Path
import requests
from tqdm import tqdm
import json
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ARGONetCDFProcessor:
    """Processes ARGO NetCDF files and extracts structured data."""
    
    def __init__(self, data_dir: str = "./data/raw"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # ARGO data URLs - Official sources
        self.argo_ftp_host = "ftp.ifremer.fr"
        self.argo_ftp_path = "/ifremer/argo"
        self.argo_metadata_url = "https://data-argo.ifremer.fr/argo/ar_index_global_meta.txt"
        self.argo_data_base_url = "https://data-argo.ifremer.fr/argo/"
        self.indian_argo_url = "https://incois.gov.in/OON/index.jsp"
        
    def download_argo_metadata(self) -> pd.DataFrame:
        """Download and parse ARGO metadata index."""
        logger.info("Downloading ARGO metadata...")
        
        try:
            response = requests.get(self.argo_metadata_url)
            response.raise_for_status()
            
            # Parse the metadata file
            lines = response.text.strip().split('\n')
            metadata_lines = []
            
            for line in lines:
                if line.startswith('#'):
                    continue
                parts = line.split(',')
                if len(parts) >= 6:
                    metadata_lines.append({
                        'file': parts[0].strip(),
                        'date': parts[1].strip(),
                        'latitude': float(parts[2]) if parts[2] != 'N' else None,
                        'longitude': float(parts[3]) if parts[3] != 'N' else None,
                        'ocean': parts[4].strip(),
                        'profiler_type': parts[5].strip(),
                        'institution': parts[6].strip() if len(parts) > 6 else None,
                        'date_update': parts[7].strip() if len(parts) > 7 else None
                    })
            
            metadata_df = pd.DataFrame(metadata_lines)
            logger.info(f"Downloaded metadata for {len(metadata_df)} ARGO profiles")
            return metadata_df
            
        except Exception as e:
            logger.error(f"Error downloading ARGO metadata: {e}")
            return pd.DataFrame()
    
    def filter_indian_ocean_data(self, metadata_df: pd.DataFrame) -> pd.DataFrame:
        """Filter metadata for Indian Ocean region."""
        # Indian Ocean bounds: 20°E to 120°E, 30°S to 30°N
        indian_ocean_mask = (
            (metadata_df['longitude'] >= 20) & 
            (metadata_df['longitude'] <= 120) &
            (metadata_df['latitude'] >= -30) & 
            (metadata_df['latitude'] <= 30)
        )
        
        indian_ocean_data = metadata_df[indian_ocean_mask].copy()
        logger.info(f"Filtered {len(indian_ocean_data)} profiles in Indian Ocean region")
        return indian_ocean_data
    
    def download_netcdf_file(self, file_path: str, output_dir: str) -> Optional[str]:
        """Download a single NetCDF file."""
        try:
            url = f"{self.argo_data_base_url}{file_path}"
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            # Create output directory structure
            output_path = Path(output_dir) / file_path
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Download file
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logger.info(f"Downloaded: {file_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error downloading {file_path}: {e}")
            return None
    
    def process_netcdf_file(self, file_path: str) -> Dict:
        """Process a single NetCDF file and extract structured data."""
        try:
            with nc.Dataset(file_path, 'r') as dataset:
                # Extract basic metadata
                metadata = {
                    'file_name': Path(file_path).name,
                    'platform_number': getattr(dataset, 'PLATFORM_NUMBER', ''),
                    'cycle_number': getattr(dataset, 'CYCLE_NUMBER', ''),
                    'direction': getattr(dataset, 'DIRECTION', ''),
                    'data_center': getattr(dataset, 'DATA_CENTRE', ''),
                    'pi_name': getattr(dataset, 'PI_NAME', ''),
                    'wmo_platform_type': getattr(dataset, 'WMO_PLATFORM_TYPE', ''),
                    'juld': getattr(dataset, 'JULD', ''),
                    'juld_qc': getattr(dataset, 'JULD_QC', ''),
                    'juld_location': getattr(dataset, 'JULD_LOCATION', ''),
                    'latitude': getattr(dataset, 'LATITUDE', ''),
                    'longitude': getattr(dataset, 'LONGITUDE', ''),
                    'position_qc': getattr(dataset, 'POSITION_QC', ''),
                    'positioning_system': getattr(dataset, 'POSITIONING_SYSTEM', ''),
                }
                
                # Extract profile data
                profile_data = {}
                
                # Get dimensions
                n_levels = dataset.dimensions.get('N_LEVELS', 0).size
                n_params = dataset.dimensions.get('N_PARAM', 0).size
                
                if n_levels > 0:
                    # Extract pressure, temperature, salinity data
                    if 'PRES' in dataset.variables:
                        profile_data['pressure'] = dataset.variables['PRES'][:].data
                        profile_data['pressure_qc'] = dataset.variables.get('PRES_QC', [])
                    
                    if 'TEMP' in dataset.variables:
                        profile_data['temperature'] = dataset.variables['TEMP'][:].data
                        profile_data['temperature_qc'] = dataset.variables.get('TEMP_QC', [])
                    
                    if 'PSAL' in dataset.variables:
                        profile_data['salinity'] = dataset.variables['PSAL'][:].data
                        profile_data['salinity_qc'] = dataset.variables.get('PSAL_QC', [])
                    
                    # Extract BGC parameters if available
                    bgc_params = ['DOXY', 'CHLA', 'BBP700', 'NITRATE', 'PH_IN_SITU_TOTAL']
                    for param in bgc_params:
                        if param in dataset.variables:
                            profile_data[param.lower()] = dataset.variables[param][:].data
                            qc_var = f"{param}_QC"
                            if qc_var in dataset.variables:
                                profile_data[f"{param.lower()}_qc"] = dataset.variables[qc_var][:]
                
                return {
                    'metadata': metadata,
                    'profile_data': profile_data,
                    'n_levels': n_levels,
                    'n_params': n_params
                }
                
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
            return {}
    
    def convert_to_dataframe(self, processed_data: Dict) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Convert processed data to pandas DataFrames."""
        metadata_df = pd.DataFrame([processed_data['metadata']])
        
        # Create profile DataFrame
        profile_data = processed_data['profile_data']
        if profile_data:
            profile_df = pd.DataFrame(profile_data)
            profile_df['file_name'] = processed_data['metadata']['file_name']
            profile_df['platform_number'] = processed_data['metadata']['platform_number']
            profile_df['cycle_number'] = processed_data['metadata']['cycle_number']
        else:
            profile_df = pd.DataFrame()
        
        return metadata_df, profile_df
    
    def process_batch(self, file_paths: List[str], max_files: int = 10) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Process a batch of NetCDF files."""
        all_metadata = []
        all_profiles = []
        
        for i, file_path in enumerate(tqdm(file_paths[:max_files], desc="Processing NetCDF files")):
            processed_data = self.process_netcdf_file(file_path)
            if processed_data:
                metadata_df, profile_df = self.convert_to_dataframe(processed_data)
                all_metadata.append(metadata_df)
                if not profile_df.empty:
                    all_profiles.append(profile_df)
        
        # Combine all data
        combined_metadata = pd.concat(all_metadata, ignore_index=True) if all_metadata else pd.DataFrame()
        combined_profiles = pd.concat(all_profiles, ignore_index=True) if all_profiles else pd.DataFrame()
        
        return combined_metadata, combined_profiles
    
    def save_processed_data(self, metadata_df: pd.DataFrame, profiles_df: pd.DataFrame, 
                          output_dir: str = "./data/processed"):
        """Save processed data to files."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Save metadata
        metadata_file = output_path / "argo_metadata.parquet"
        metadata_df.to_parquet(metadata_file, index=False)
        logger.info(f"Saved metadata to {metadata_file}")
        
        # Save profiles
        if not profiles_df.empty:
            profiles_file = output_path / "argo_profiles.parquet"
            profiles_df.to_parquet(profiles_file, index=False)
            logger.info(f"Saved profiles to {profiles_file}")
        
        # Save as CSV for compatibility
        metadata_csv = output_path / "argo_metadata.csv"
        metadata_df.to_csv(metadata_csv, index=False)
        
        if not profiles_df.empty:
            profiles_csv = output_path / "argo_profiles.csv"
            profiles_df.to_csv(profiles_csv, index=False)


def main():
    """Main function to demonstrate the processor."""
    processor = ARGONetCDFProcessor()
    
    # Download and filter metadata
    metadata_df = processor.download_argo_metadata()
    if metadata_df.empty:
        logger.error("Failed to download metadata")
        return
    
    # Filter for Indian Ocean
    indian_ocean_data = processor.filter_indian_ocean_data(metadata_df)
    
    # Download a few sample files
    sample_files = indian_ocean_data['file'].head(5).tolist()
    downloaded_files = []
    
    for file_path in sample_files:
        downloaded_file = processor.download_netcdf_file(file_path, "./data/raw")
        if downloaded_file:
            downloaded_files.append(downloaded_file)
    
    # Process downloaded files
    if downloaded_files:
        metadata_df, profiles_df = processor.process_batch(downloaded_files)
        processor.save_processed_data(metadata_df, profiles_df)
        logger.info(f"Processed {len(downloaded_files)} files successfully")


if __name__ == "__main__":
    main()
