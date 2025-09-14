"""
Data loader for inserting ARGO data into PostgreSQL database.

This module handles the insertion of processed ARGO data into the database
and provides utilities for data validation and bulk operations.
"""

import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List, Dict, Optional, Tuple
import logging
from datetime import datetime
import json

from .models import ARGOFloat, ARGOProfile, ARGOTrajectory, DatabaseManager

logger = logging.getLogger(__name__)


class ARGODataLoader:
    """Handles loading ARGO data into the database."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def load_float_metadata(self, metadata_df: pd.DataFrame) -> Tuple[int, int]:
        """Load ARGO float metadata into the database."""
        session = self.db_manager.get_session()
        success_count = 0
        error_count = 0
        
        try:
            for _, row in metadata_df.iterrows():
                try:
                    # Convert date strings to datetime objects
                    juld = self._parse_julian_date(row.get('juld'))
                    juld_location = self._parse_julian_date(row.get('juld_location'))
                    date_update = self._parse_date(row.get('date_update'))
                    
                    # Create ARGOFloat object
                    argo_float = ARGOFloat(
                        platform_number=row.get('platform_number', ''),
                        wmo_platform_type=row.get('wmo_platform_type', ''),
                        data_center=row.get('data_center', ''),
                        pi_name=row.get('pi_name', ''),
                        institution=row.get('institution', ''),
                        profiler_type=row.get('profiler_type', ''),
                        ocean=row.get('ocean', ''),
                        latitude=row.get('latitude'),
                        longitude=row.get('longitude'),
                        juld=juld,
                        juld_qc=row.get('juld_qc', ''),
                        juld_location=juld_location,
                        position_qc=row.get('position_qc', ''),
                        positioning_system=row.get('positioning_system', ''),
                        file_name=row.get('file_name', ''),
                        date_update=date_update,
                        metadata=row.to_dict()
                    )
                    
                    session.add(argo_float)
                    success_count += 1
                    
                except Exception as e:
                    logger.error(f"Error processing float metadata row: {e}")
                    error_count += 1
                    continue
            
            session.commit()
            logger.info(f"Loaded {success_count} float metadata records, {error_count} errors")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading float metadata: {e}")
            raise
        finally:
            session.close()
        
        return success_count, error_count
    
    def load_profile_data(self, profiles_df: pd.DataFrame) -> Tuple[int, int]:
        """Load ARGO profile data into the database."""
        session = self.db_manager.get_session()
        success_count = 0
        error_count = 0
        
        try:
            # Process profiles in batches to avoid memory issues
            batch_size = 1000
            total_rows = len(profiles_df)
            
            for start_idx in range(0, total_rows, batch_size):
                end_idx = min(start_idx + batch_size, total_rows)
                batch_df = profiles_df.iloc[start_idx:end_idx]
                
                for _, row in batch_df.iterrows():
                    try:
                        # Create ARGOProfile object
                        profile = ARGOProfile(
                            platform_number=row.get('platform_number', ''),
                            cycle_number=row.get('cycle_number', 0),
                            direction=row.get('direction', ''),
                            level=row.get('level', 0),
                            pressure=row.get('pressure'),
                            pressure_qc=row.get('pressure_qc', ''),
                            temperature=row.get('temperature'),
                            temperature_qc=row.get('temperature_qc', ''),
                            salinity=row.get('salinity'),
                            salinity_qc=row.get('salinity_qc', ''),
                            doxy=row.get('doxy'),
                            doxy_qc=row.get('doxy_qc', ''),
                            chla=row.get('chla'),
                            chla_qc=row.get('chla_qc', ''),
                            bbp700=row.get('bbp700'),
                            bbp700_qc=row.get('bbp700_qc', ''),
                            nitrate=row.get('nitrate'),
                            nitrate_qc=row.get('nitrate_qc', ''),
                            ph_in_situ_total=row.get('ph_in_situ_total'),
                            ph_in_situ_total_qc=row.get('ph_in_situ_total_qc', ''),
                            additional_data=row.to_dict()
                        )
                        
                        session.add(profile)
                        success_count += 1
                        
                    except Exception as e:
                        logger.error(f"Error processing profile row: {e}")
                        error_count += 1
                        continue
                
                # Commit batch
                session.commit()
                logger.info(f"Processed batch {start_idx}-{end_idx} of {total_rows}")
            
            logger.info(f"Loaded {success_count} profile records, {error_count} errors")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading profile data: {e}")
            raise
        finally:
            session.close()
        
        return success_count, error_count
    
    def load_trajectory_data(self, trajectory_df: pd.DataFrame) -> Tuple[int, int]:
        """Load ARGO trajectory data into the database."""
        session = self.db_manager.get_session()
        success_count = 0
        error_count = 0
        
        try:
            for _, row in trajectory_df.iterrows():
                try:
                    juld = self._parse_julian_date(row.get('juld'))
                    
                    trajectory = ARGOTrajectory(
                        platform_number=row.get('platform_number', ''),
                        cycle_number=row.get('cycle_number', 0),
                        latitude=row.get('latitude'),
                        longitude=row.get('longitude'),
                        juld=juld,
                        position_qc=row.get('position_qc', ''),
                        trajectory_data=row.to_dict()
                    )
                    
                    session.add(trajectory)
                    success_count += 1
                    
                except Exception as e:
                    logger.error(f"Error processing trajectory row: {e}")
                    error_count += 1
                    continue
            
            session.commit()
            logger.info(f"Loaded {success_count} trajectory records, {error_count} errors")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading trajectory data: {e}")
            raise
        finally:
            session.close()
        
        return success_count, error_count
    
    def _parse_julian_date(self, julian_str: str) -> Optional[datetime]:
        """Parse Julian date string to datetime object."""
        if not julian_str or julian_str == '' or julian_str == 'N':
            return None
        
        try:
            # ARGO Julian dates are typically in format like "20230315.123456"
            if '.' in julian_str:
                date_part, time_part = julian_str.split('.')
                year = int(date_part[:4])
                month = int(date_part[4:6])
                day = int(date_part[6:8])
                
                # Convert time part (fraction of day)
                time_fraction = float('0.' + time_part)
                hours = int(time_fraction * 24)
                minutes = int((time_fraction * 24 - hours) * 60)
                seconds = int(((time_fraction * 24 - hours) * 60 - minutes) * 60)
                
                return datetime(year, month, day, hours, minutes, seconds)
            else:
                # Simple date format
                year = int(julian_str[:4])
                month = int(julian_str[4:6])
                day = int(julian_str[6:8])
                return datetime(year, month, day)
                
        except (ValueError, IndexError) as e:
            logger.warning(f"Could not parse Julian date '{julian_str}': {e}")
            return None
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse date string to datetime object."""
        if not date_str or date_str == '' or date_str == 'N':
            return None
        
        try:
            # Try different date formats
            formats = [
                '%Y%m%d',
                '%Y-%m-%d',
                '%Y%m%d%H%M%S',
                '%Y-%m-%d %H:%M:%S'
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
            
            logger.warning(f"Could not parse date '{date_str}'")
            return None
            
        except Exception as e:
            logger.warning(f"Error parsing date '{date_str}': {e}")
            return None
    
    def validate_data(self, df: pd.DataFrame, data_type: str) -> pd.DataFrame:
        """Validate and clean data before loading."""
        if data_type == 'metadata':
            # Validate required fields
            required_fields = ['platform_number', 'file_name']
            for field in required_fields:
                if field not in df.columns:
                    raise ValueError(f"Required field '{field}' missing from metadata")
            
            # Clean data
            df = df.dropna(subset=['platform_number', 'file_name'])
            df = df[df['platform_number'] != '']
            df = df[df['file_name'] != '']
            
        elif data_type == 'profiles':
            # Validate required fields
            required_fields = ['platform_number', 'cycle_number']
            for field in required_fields:
                if field not in df.columns:
                    raise ValueError(f"Required field '{field}' missing from profiles")
            
            # Clean data
            df = df.dropna(subset=['platform_number'])
            df['cycle_number'] = df['cycle_number'].fillna(0).astype(int)
            
        return df
    
    def get_data_summary(self) -> Dict:
        """Get summary statistics of loaded data."""
        session = self.db_manager.get_session()
        
        try:
            summary = {
                'total_floats': session.query(ARGOFloat).count(),
                'total_profiles': session.query(ARGOProfile).count(),
                'total_trajectories': session.query(ARGOTrajectory).count(),
                'unique_platforms': session.query(ARGOFloat.platform_number).distinct().count(),
                'date_range': {
                    'earliest': session.query(ARGOFloat.juld).filter(ARGOFloat.juld.isnot(None)).min(),
                    'latest': session.query(ARGOFloat.juld).filter(ARGOFloat.juld.isnot(None)).max()
                }
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Error getting data summary: {e}")
            return {}
        finally:
            session.close()


def load_argo_data_from_files(metadata_file: str, profiles_file: str, 
                             trajectory_file: Optional[str] = None):
    """Load ARGO data from processed files into the database."""
    db_manager = DatabaseManager()
    loader = ARGODataLoader(db_manager)
    
    try:
        # Load metadata
        logger.info("Loading metadata...")
        metadata_df = pd.read_parquet(metadata_file)
        metadata_df = loader.validate_data(metadata_df, 'metadata')
        metadata_success, metadata_errors = loader.load_float_metadata(metadata_df)
        
        # Load profiles
        logger.info("Loading profiles...")
        profiles_df = pd.read_parquet(profiles_file)
        profiles_df = loader.validate_data(profiles_df, 'profiles')
        profiles_success, profiles_errors = loader.load_profile_data(profiles_df)
        
        # Load trajectories if available
        trajectory_success, trajectory_errors = 0, 0
        if trajectory_file and os.path.exists(trajectory_file):
            logger.info("Loading trajectories...")
            trajectory_df = pd.read_parquet(trajectory_file)
            trajectory_success, trajectory_errors = loader.load_trajectory_data(trajectory_df)
        
        # Get summary
        summary = loader.get_data_summary()
        
        logger.info("Data loading completed:")
        logger.info(f"Metadata: {metadata_success} success, {metadata_errors} errors")
        logger.info(f"Profiles: {profiles_success} success, {profiles_errors} errors")
        logger.info(f"Trajectories: {trajectory_success} success, {trajectory_errors} errors")
        logger.info(f"Summary: {summary}")
        
    except Exception as e:
        logger.error(f"Error loading data: {e}")
        raise
    finally:
        db_manager.close()


if __name__ == "__main__":
    # Example usage
    import os
    
    metadata_file = "./data/processed/argo_metadata.parquet"
    profiles_file = "./data/processed/argo_profiles.parquet"
    
    if os.path.exists(metadata_file) and os.path.exists(profiles_file):
        load_argo_data_from_files(metadata_file, profiles_file)
    else:
        print("Processed data files not found. Run the NetCDF processor first.")
