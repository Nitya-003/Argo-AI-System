"""
Database models for ARGO data storage.

This module defines SQLAlchemy models for storing ARGO float metadata
and profile data in PostgreSQL.
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import JSONB, ARRAY
from datetime import datetime
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from config.env
load_dotenv('config.env')

Base = declarative_base()


class ARGOFloat(Base):
    """Model for ARGO float metadata."""
    
    __tablename__ = 'argo_floats'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    platform_number = Column(String(20), unique=True, nullable=False, index=True)
    wmo_platform_type = Column(String(50))
    data_center = Column(String(100))
    pi_name = Column(String(200))
    institution = Column(String(200))
    profiler_type = Column(String(50))
    ocean = Column(String(50))
    
    # Location and timing
    latitude = Column(Float)
    longitude = Column(Float)
    juld = Column(DateTime)  # Julian day
    juld_qc = Column(String(10))
    juld_location = Column(DateTime)
    position_qc = Column(String(10))
    positioning_system = Column(String(50))
    
    # File information
    file_name = Column(String(200), unique=True, nullable=False)
    date_update = Column(DateTime)
    
    # Additional metadata
    additional_metadata = Column(JSONB)  # Store additional NetCDF attributes
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_lat_lon', 'latitude', 'longitude'),
        Index('idx_juld', 'juld'),
        Index('idx_ocean', 'ocean'),
        Index('idx_platform_type', 'wmo_platform_type'),
    )


class ARGOProfile(Base):
    """Model for ARGO profile data (measurements at different depths)."""
    
    __tablename__ = 'argo_profiles'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    platform_number = Column(String(20), nullable=False, index=True)
    cycle_number = Column(Integer, nullable=False)
    direction = Column(String(10))  # 'A' for ascending, 'D' for descending
    
    # Depth/level information
    level = Column(Integer, nullable=False)  # Depth level index
    pressure = Column(Float)  # Pressure in dbar
    pressure_qc = Column(String(10))
    
    # Core measurements
    temperature = Column(Float)  # Temperature in degrees Celsius
    temperature_qc = Column(String(10))
    salinity = Column(Float)  # Practical salinity
    salinity_qc = Column(String(10))
    
    # BGC parameters (if available)
    doxy = Column(Float)  # Dissolved oxygen
    doxy_qc = Column(String(10))
    chla = Column(Float)  # Chlorophyll-a
    chla_qc = Column(String(10))
    bbp700 = Column(Float)  # Backscattering at 700nm
    bbp700_qc = Column(String(10))
    nitrate = Column(Float)  # Nitrate concentration
    nitrate_qc = Column(String(10))
    ph_in_situ_total = Column(Float)  # pH
    ph_in_situ_total_qc = Column(String(10))
    
    # Additional data
    additional_data = Column(JSONB)  # Store other parameters
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_platform_cycle', 'platform_number', 'cycle_number'),
        Index('idx_pressure', 'pressure'),
        Index('idx_temperature', 'temperature'),
        Index('idx_salinity', 'salinity'),
    )


class ARGOTrajectory(Base):
    """Model for ARGO float trajectory data."""
    
    __tablename__ = 'argo_trajectories'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    platform_number = Column(String(20), nullable=False, index=True)
    cycle_number = Column(Integer, nullable=False)
    
    # Position data
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    juld = Column(DateTime, nullable=False)
    position_qc = Column(String(10))
    
    # Additional trajectory data
    trajectory_data = Column(JSONB)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_platform_cycle_traj', 'platform_number', 'cycle_number'),
        Index('idx_lat_lon_traj', 'latitude', 'longitude'),
        Index('idx_juld_traj', 'juld'),
    )


class QueryLog(Base):
    """Model for logging user queries and responses."""
    
    __tablename__ = 'query_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_query = Column(Text, nullable=False)
    sql_query = Column(Text)
    response_data = Column(JSONB)
    execution_time = Column(Float)  # Query execution time in seconds
    success = Column(Boolean, default=True)
    error_message = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_created_at', 'created_at'),
        Index('idx_success', 'success'),
    )


class DatabaseManager:
    """Database connection and session management."""
    
    def __init__(self, database_url: Optional[str] = None):
        if database_url is None:
            # Build database URL from environment variables
            host = os.getenv('POSTGRES_HOST', 'localhost')
            port = os.getenv('POSTGRES_PORT', '5432')
            db = os.getenv('POSTGRES_DB', 'argo_data')
            user = os.getenv('POSTGRES_USER', 'bhavya')
            password = os.getenv('POSTGRES_PASSWORD', '')
            
            database_url = f'postgresql://{user}:{password}@{host}:{port}/{db}'
        
        self.engine = create_engine(database_url, echo=False)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
    
    def create_tables(self):
        """Create all database tables."""
        Base.metadata.create_all(bind=self.engine)
        print("Database tables created successfully")
    
    def drop_tables(self):
        """Drop all database tables."""
        Base.metadata.drop_all(bind=self.engine)
        print("Database tables dropped successfully")
    
    def get_session(self):
        """Get a database session."""
        return self.SessionLocal()
    
    def close(self):
        """Close the database connection."""
        self.engine.dispose()


def create_database_schema():
    """Create the database schema."""
    db_manager = DatabaseManager()
    db_manager.create_tables()
    db_manager.close()


def get_database_session():
    """Get a database session for use in other modules."""
    db_manager = DatabaseManager()
    return db_manager.get_session()


if __name__ == "__main__":
    # Create database schema
    create_database_schema()
