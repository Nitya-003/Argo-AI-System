"""
Vector database implementation for ARGO data metadata storage and retrieval.

This module provides functionality to store ARGO metadata as embeddings
and perform semantic search using ChromaDB and FAISS.
"""

import os
import json
import logging
from typing import List, Dict, Optional, Tuple, Any
import pandas as pd
import numpy as np
from pathlib import Path

# Vector database imports
import chromadb
from chromadb.config import Settings
import faiss
from sentence_transformers import SentenceTransformer

# Database imports
from sqlalchemy.orm import Session
from .models import ARGOFloat, ARGOProfile, DatabaseManager

logger = logging.getLogger(__name__)


class ARGOVectorDatabase:
    """Vector database for ARGO metadata storage and semantic search."""
    
    def __init__(self, 
                 chroma_persist_dir: str = "./data/chroma_db",
                 faiss_index_path: str = "./data/faiss_index",
                 embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        
        self.chroma_persist_dir = Path(chroma_persist_dir)
        self.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        
        self.faiss_index_path = Path(faiss_index_path)
        self.faiss_index_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer(embedding_model)
        self.embedding_dim = self.embedding_model.get_sentence_embedding_dimension()
        
        # Initialize ChromaDB
        self.chroma_client = chromadb.PersistentClient(
            path=str(self.chroma_persist_dir),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Initialize collections
        self.float_collection = self.chroma_client.get_or_create_collection(
            name="argo_floats",
            metadata={"description": "ARGO float metadata embeddings"}
        )
        
        self.profile_collection = self.chroma_client.get_or_create_collection(
            name="argo_profiles", 
            metadata={"description": "ARGO profile data embeddings"}
        )
        
        # FAISS index for fast similarity search
        self.faiss_index = None
        self.faiss_ids = []
        self._load_faiss_index()
    
    def _load_faiss_index(self):
        """Load existing FAISS index if available."""
        index_file = self.faiss_index_path / "index.faiss"
        ids_file = self.faiss_index_path / "ids.json"
        
        if index_file.exists() and ids_file.exists():
            try:
                self.faiss_index = faiss.read_index(str(index_file))
                with open(ids_file, 'r') as f:
                    self.faiss_ids = json.load(f)
                logger.info(f"Loaded FAISS index with {len(self.faiss_ids)} vectors")
            except Exception as e:
                logger.warning(f"Could not load FAISS index: {e}")
                self._create_faiss_index()
        else:
            self._create_faiss_index()
    
    def _create_faiss_index(self):
        """Create a new FAISS index."""
        self.faiss_index = faiss.IndexFlatIP(self.embedding_dim)  # Inner product for cosine similarity
        self.faiss_ids = []
        logger.info("Created new FAISS index")
    
    def _save_faiss_index(self):
        """Save FAISS index to disk."""
        index_file = self.faiss_index_path / "index.faiss"
        ids_file = self.faiss_index_path / "ids.json"
        
        faiss.write_index(self.faiss_index, str(index_file))
        with open(ids_file, 'w') as f:
            json.dump(self.faiss_ids, f)
        
        logger.info(f"Saved FAISS index with {len(self.faiss_ids)} vectors")
    
    def create_float_embedding(self, float_data: Dict) -> str:
        """Create embedding text for ARGO float metadata."""
        # Combine relevant fields into a searchable text
        text_parts = []
        
        if float_data.get('platform_number'):
            text_parts.append(f"Platform: {float_data['platform_number']}")
        
        if float_data.get('ocean'):
            text_parts.append(f"Ocean: {float_data['ocean']}")
        
        if float_data.get('profiler_type'):
            text_parts.append(f"Type: {float_data['profiler_type']}")
        
        if float_data.get('data_center'):
            text_parts.append(f"Data center: {float_data['data_center']}")
        
        if float_data.get('institution'):
            text_parts.append(f"Institution: {float_data['institution']}")
        
        if float_data.get('pi_name'):
            text_parts.append(f"PI: {float_data['pi_name']}")
        
        # Add location information
        if float_data.get('latitude') and float_data.get('longitude'):
            lat, lon = float_data['latitude'], float_data['longitude']
            text_parts.append(f"Location: {lat:.2f}°N, {lon:.2f}°E")
            
            # Add region information based on coordinates
            region = self._get_region_name(lat, lon)
            if region:
                text_parts.append(f"Region: {region}")
        
        # Add date information
        if float_data.get('juld'):
            text_parts.append(f"Date: {float_data['juld']}")
        
        return " | ".join(text_parts)
    
    def create_profile_embedding(self, profile_data: Dict) -> str:
        """Create embedding text for ARGO profile data."""
        text_parts = []
        
        if profile_data.get('platform_number'):
            text_parts.append(f"Platform: {profile_data['platform_number']}")
        
        if profile_data.get('cycle_number'):
            text_parts.append(f"Cycle: {profile_data['cycle_number']}")
        
        # Add measurement information
        measurements = []
        if profile_data.get('temperature') is not None:
            measurements.append(f"Temperature: {profile_data['temperature']:.2f}°C")
        
        if profile_data.get('salinity') is not None:
            measurements.append(f"Salinity: {profile_data['salinity']:.2f}")
        
        if profile_data.get('pressure') is not None:
            measurements.append(f"Pressure: {profile_data['pressure']:.1f} dbar")
        
        # BGC parameters
        bgc_params = []
        if profile_data.get('doxy') is not None:
            bgc_params.append(f"Oxygen: {profile_data['doxy']:.2f}")
        
        if profile_data.get('chla') is not None:
            bgc_params.append(f"Chlorophyll: {profile_data['chla']:.3f}")
        
        if profile_data.get('nitrate') is not None:
            bgc_params.append(f"Nitrate: {profile_data['nitrate']:.2f}")
        
        if measurements:
            text_parts.append("Measurements: " + ", ".join(measurements))
        
        if bgc_params:
            text_parts.append("BGC: " + ", ".join(bgc_params))
        
        return " | ".join(text_parts)
    
    def _get_region_name(self, latitude: float, longitude: float) -> str:
        """Get region name based on coordinates."""
        # Indian Ocean regions
        if 20 <= longitude <= 120 and -30 <= latitude <= 30:
            if 60 <= longitude <= 80 and 5 <= latitude <= 25:
                return "Arabian Sea"
            elif 80 <= longitude <= 100 and -10 <= latitude <= 10:
                return "Bay of Bengal"
            elif 100 <= longitude <= 120 and -10 <= latitude <= 10:
                return "Eastern Indian Ocean"
            elif 20 <= longitude <= 60 and -30 <= latitude <= 30:
                return "Western Indian Ocean"
            else:
                return "Indian Ocean"
        
        # Other ocean regions
        elif -180 <= longitude <= -60 and -60 <= latitude <= 60:
            return "Atlantic Ocean"
        elif 120 <= longitude <= 240 and -60 <= latitude <= 60:
            return "Pacific Ocean"
        elif -60 <= longitude <= 20 and -60 <= latitude <= 60:
            return "Atlantic Ocean"
        else:
            return "Global Ocean"
    
    def add_float_embeddings(self, float_data: List[Dict]):
        """Add ARGO float embeddings to vector database."""
        texts = []
        metadatas = []
        ids = []
        
        for i, float_info in enumerate(float_data):
            # Create embedding text
            text = self.create_float_embedding(float_info)
            texts.append(text)
            
            # Store metadata
            metadata = {
                'platform_number': float_info.get('platform_number', ''),
                'ocean': float_info.get('ocean', ''),
                'latitude': float_info.get('latitude'),
                'longitude': float_info.get('longitude'),
                'juld': str(float_info.get('juld', '')),
                'data_center': float_info.get('data_center', ''),
                'profiler_type': float_info.get('profiler_type', '')
            }
            metadatas.append(metadata)
            
            # Create unique ID
            platform_num = float_info.get('platform_number', f'unknown_{i}')
            ids.append(f"float_{platform_num}")
        
        # Add to ChromaDB
        self.float_collection.add(
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
        
        # Add to FAISS index
        embeddings = self.embedding_model.encode(texts)
        self.faiss_index.add(embeddings.astype('float32'))
        self.faiss_ids.extend(ids)
        
        logger.info(f"Added {len(float_data)} float embeddings to vector database")
    
    def add_profile_embeddings(self, profile_data: List[Dict]):
        """Add ARGO profile embeddings to vector database."""
        texts = []
        metadatas = []
        ids = []
        
        for i, profile_info in enumerate(profile_data):
            # Create embedding text
            text = self.create_profile_embedding(profile_info)
            texts.append(text)
            
            # Store metadata
            metadata = {
                'platform_number': profile_info.get('platform_number', ''),
                'cycle_number': profile_info.get('cycle_number', 0),
                'level': profile_info.get('level', 0),
                'pressure': profile_info.get('pressure'),
                'temperature': profile_info.get('temperature'),
                'salinity': profile_info.get('salinity')
            }
            metadatas.append(metadata)
            
            # Create unique ID
            platform_num = profile_info.get('platform_number', f'unknown_{i}')
            cycle_num = profile_info.get('cycle_number', 0)
            level = profile_info.get('level', 0)
            ids.append(f"profile_{platform_num}_{cycle_num}_{level}")
        
        # Add to ChromaDB
        self.profile_collection.add(
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
        
        logger.info(f"Added {len(profile_data)} profile embeddings to vector database")
    
    def search_floats(self, query: str, n_results: int = 10) -> List[Dict]:
        """Search for ARGO floats using semantic similarity."""
        # Get query embedding
        query_embedding = self.embedding_model.encode([query])
        
        # Search using FAISS
        scores, indices = self.faiss_index.search(query_embedding.astype('float32'), n_results)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.faiss_ids):
                float_id = self.faiss_ids[idx]
                
                # Get full document from ChromaDB
                chroma_result = self.float_collection.get(ids=[float_id])
                if chroma_result['documents']:
                    results.append({
                        'id': float_id,
                        'document': chroma_result['documents'][0],
                        'metadata': chroma_result['metadatas'][0],
                        'similarity_score': float(score)
                    })
        
        return results
    
    def search_profiles(self, query: str, n_results: int = 10) -> List[Dict]:
        """Search for ARGO profiles using semantic similarity."""
        # Get query embedding
        query_embedding = self.embedding_model.encode([query])
        
        # Search in ChromaDB
        results = self.profile_collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=n_results
        )
        
        formatted_results = []
        for i in range(len(results['ids'][0])):
            formatted_results.append({
                'id': results['ids'][0][i],
                'document': results['documents'][0][i],
                'metadata': results['metadatas'][0][i],
                'similarity_score': results['distances'][0][i]
            })
        
        return formatted_results
    
    def get_similar_floats(self, platform_number: str, n_results: int = 5) -> List[Dict]:
        """Find floats similar to a given platform."""
        # Get the float's embedding
        float_results = self.float_collection.get(
            where={"platform_number": platform_number},
            limit=1
        )
        
        if not float_results['documents']:
            return []
        
        # Use the document as query
        query = float_results['documents'][0]
        return self.search_floats(query, n_results + 1)[1:]  # Exclude the original
    
    def save_index(self):
        """Save the vector database index."""
        self._save_faiss_index()
        logger.info("Vector database index saved")
    
    def get_collection_stats(self) -> Dict:
        """Get statistics about the vector database collections."""
        float_count = self.float_collection.count()
        profile_count = self.profile_collection.count()
        
        return {
            'float_embeddings': float_count,
            'profile_embeddings': profile_count,
            'faiss_vectors': len(self.faiss_ids),
            'embedding_dimension': self.embedding_dim
        }


def populate_vector_database_from_postgres(db_manager: DatabaseManager, 
                                         vector_db: ARGOVectorDatabase,
                                         batch_size: int = 1000):
    """Populate vector database with data from PostgreSQL."""
    session = db_manager.get_session()
    
    try:
        # Get float metadata
        logger.info("Loading float metadata from PostgreSQL...")
        floats = session.query(ARGOFloat).all()
        
        float_data = []
        for float_obj in floats:
            float_data.append({
                'platform_number': float_obj.platform_number,
                'ocean': float_obj.ocean,
                'latitude': float_obj.latitude,
                'longitude': float_obj.longitude,
                'juld': float_obj.juld,
                'data_center': float_obj.data_center,
                'profiler_type': float_obj.profiler_type,
                'institution': float_obj.institution,
                'pi_name': float_obj.pi_name
            })
        
        # Add to vector database in batches
        for i in range(0, len(float_data), batch_size):
            batch = float_data[i:i + batch_size]
            vector_db.add_float_embeddings(batch)
            logger.info(f"Processed float batch {i//batch_size + 1}")
        
        # Get profile data (sample for demonstration)
        logger.info("Loading profile data from PostgreSQL...")
        profiles = session.query(ARGOProfile).limit(10000).all()  # Limit for demo
        
        profile_data = []
        for profile_obj in profiles:
            profile_data.append({
                'platform_number': profile_obj.platform_number,
                'cycle_number': profile_obj.cycle_number,
                'level': profile_obj.level,
                'pressure': profile_obj.pressure,
                'temperature': profile_obj.temperature,
                'salinity': profile_obj.salinity,
                'doxy': profile_obj.doxy,
                'chla': profile_obj.chla,
                'nitrate': profile_obj.nitrate
            })
        
        # Add to vector database in batches
        for i in range(0, len(profile_data), batch_size):
            batch = profile_data[i:i + batch_size]
            vector_db.add_profile_embeddings(batch)
            logger.info(f"Processed profile batch {i//batch_size + 1}")
        
        # Save index
        vector_db.save_index()
        
        # Get stats
        stats = vector_db.get_collection_stats()
        logger.info(f"Vector database populated: {stats}")
        
    except Exception as e:
        logger.error(f"Error populating vector database: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    # Example usage
    vector_db = ARGOVectorDatabase()
    
    # Test search
    results = vector_db.search_floats("Arabian Sea temperature profiles", n_results=5)
    for result in results:
        print(f"Score: {result['similarity_score']:.3f}")
        print(f"Document: {result['document']}")
        print(f"Metadata: {result['metadata']}")
        print("---")
