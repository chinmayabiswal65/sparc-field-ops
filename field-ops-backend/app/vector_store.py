"""Vector store for SOP document embeddings and similarity search."""

import json
import numpy as np
import pickle
from pathlib import Path
from typing import List, Tuple, Optional
from openai import AzureOpenAI
import logging

from app.models import SOPDocument
from app.config import get_settings

logger = logging.getLogger(__name__)


class VectorStore:
    """In-memory vector store with precomputed embeddings."""
    
    def __init__(self):
        """Initialize vector store."""
        self.settings = get_settings()
        self.client = None
        self.mock_mode = False
        
        # Try to initialize Azure OpenAI client
        try:
            if (self.settings.azure_openai_api_key and 
                self.settings.azure_openai_api_key != "your_azure_openai_api_key_here" and
                self.settings.azure_openai_endpoint and
                "your-resource-name" not in self.settings.azure_openai_endpoint):
                self.client = AzureOpenAI(
                    api_key=self.settings.azure_openai_api_key,
                    api_version=self.settings.azure_openai_api_version,
                    azure_endpoint=self.settings.azure_openai_endpoint
                )
                logger.info("Azure OpenAI client initialized")
            else:
                logger.warning("Azure OpenAI credentials not configured. Running in MOCK MODE.")
                self.mock_mode = True
        except Exception as e:
            logger.warning(f"Failed to initialize Azure OpenAI client: {e}. Running in MOCK MODE.")
            self.mock_mode = True
        
        self.sops: List[SOPDocument] = []
        self.embeddings: Optional[np.ndarray] = None
        self.is_initialized = False
        self.embeddings_cache_path = "app/data/embeddings_cache.pkl"
    
    def load_sops(self, file_path: str) -> None:
        """Load SOP documents from JSON file."""
        logger.info(f"Loading SOPs from {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle both array format and object with "documents" key
            if isinstance(data, dict) and "documents" in data:
                sop_list = data["documents"]
                logger.info(f"Loaded dataset: {data.get('name', 'Unknown')}, version {data.get('version', 'N/A')}")
            elif isinstance(data, list):
                sop_list = data
            else:
                raise ValueError("Invalid JSON format: expected array or object with 'documents' key")
            
            self.sops = [SOPDocument(**sop) for sop in sop_list]
            logger.info(f"Loaded {len(self.sops)} SOP documents")
        
        except FileNotFoundError:
            logger.error(f"SOP data file not found: {file_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in SOP data file: {e}")
            raise
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """Get embedding vector for text."""
        if self.mock_mode:
            # Return random embedding in mock mode
            np.random.seed(hash(text) % (2**32))
            return np.random.rand(3072).astype(np.float32)
        
        try:
            response = self.client.embeddings.create(
                input=text,
                model=self.settings.azure_embedding_deployment
            )
            return np.array(response.data[0].embedding)
        
        except Exception as e:
            logger.error(f"Error getting embedding: {e}")
            raise
    
    def _load_cached_embeddings(self) -> bool:
        """Load embeddings from cache if available."""
        cache_path = Path(self.embeddings_cache_path)
        if cache_path.exists():
            try:
                with open(cache_path, 'rb') as f:
                    cached_data = pickle.load(f)
                    if len(cached_data['sop_ids']) == len(self.sops):
                        # Verify IDs match
                        current_ids = [sop.id for sop in self.sops]
                        if cached_data['sop_ids'] == current_ids:
                            self.embeddings = cached_data['embeddings']
                            logger.info(f"Loaded {len(self.sops)} embeddings from cache")
                            return True
            except Exception as e:
                logger.warning(f"Failed to load cache: {e}")
        return False
    
    def _save_embeddings_cache(self) -> None:
        """Save embeddings to cache."""
        try:
            cache_data = {
                'sop_ids': [sop.id for sop in self.sops],
                'embeddings': self.embeddings
            }
            cache_path = Path(self.embeddings_cache_path)
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            with open(cache_path, 'wb') as f:
                pickle.dump(cache_data, f)
            logger.info("Embeddings cached successfully")
        except Exception as e:
            logger.warning(f"Failed to save cache: {e}")
    
    def precompute_embeddings(self) -> None:
        """Precompute embeddings for all SOP texts."""
        if not self.sops:
            raise ValueError("No SOPs loaded. Call load_sops() first.")
        
        # Try to load from cache first (skip in mock mode)
        if not self.mock_mode and self._load_cached_embeddings():
            self.is_initialized = True
            return
        
        if self.mock_mode:
            logger.info(f"Generating mock embeddings for {len(self.sops)} SOPs (no API calls)...")
        else:
            logger.info(f"Precomputing embeddings for {len(self.sops)} SOPs (this will make {len(self.sops)} API calls)...")
        
        embeddings_list = []
        for i, sop in enumerate(self.sops):
            if (i + 1) % 10 == 0:
                logger.info(f"Progress: {i + 1}/{len(self.sops)}")
            
            embedding = self._get_embedding(sop.text)
            embeddings_list.append(embedding)
        
        self.embeddings = np.vstack(embeddings_list)
        self.is_initialized = True
        logger.info("Embeddings precomputed successfully")
        
        # Save to cache (skip in mock mode)
        if not self.mock_mode:
            self._save_embeddings_cache()
    
    def initialize(self) -> None:
        """Initialize vector store with SOPs and embeddings."""
        self.load_sops(self.settings.sop_data_path)
        self.precompute_embeddings()
    
    @staticmethod
    def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors."""
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
    
    def search(
        self,
        query: str,
        region: Optional[str] = None,
        crop_type: Optional[str] = None,
        top_k: int = 5
    ) -> List[Tuple[SOPDocument, float]]:
        """
        Search for similar SOPs.
        
        Args:
            query: Search query text
            region: Filter by region
            crop_type: Filter by crop/forest type
            top_k: Number of results to return
        
        Returns:
            List of (SOPDocument, similarity_score) tuples
        """
        if not self.is_initialized:
            raise RuntimeError("Vector store not initialized")
        
        # Get query embedding
        query_embedding = self._get_embedding(query)
        
        # Filter SOPs by metadata
        indices = []
        for i, sop in enumerate(self.sops):
            matches = True
            
            if region and sop.region.lower() != region.lower():
                matches = False
            
            if crop_type and sop.crop_or_forest_type.lower() != crop_type.lower():
                matches = False
            
            if matches:
                indices.append(i)
        
        if not indices:
            logger.warning(f"No SOPs match filters: region={region}, crop_type={crop_type}")
            return []
        
        # Calculate similarities for filtered SOPs
        filtered_embeddings = self.embeddings[indices]
        similarities = []
        
        for embedding in filtered_embeddings:
            sim = self.cosine_similarity(query_embedding, embedding)
            similarities.append(sim)
        
        # Get top k results
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            sop_idx = indices[idx]
            similarity = similarities[idx]
            results.append((self.sops[sop_idx], similarity))
        
        return results
    
    def get_sop_by_id(self, sop_id: str) -> Optional[SOPDocument]:
        """Get SOP document by ID."""
        for sop in self.sops:
            if sop.id == sop_id:
                return sop
        return None
    
    def get_all_sops(self) -> List[SOPDocument]:
        """Get all SOP documents."""
        return self.sops
    
    def get_unique_values(self) -> dict:
        """Get unique values for each filter field."""
        regions = sorted(set(sop.region for sop in self.sops))
        domains = sorted(set(sop.domain for sop in self.sops))
        categories = sorted(set(sop.category for sop in self.sops))
        crop_types = sorted(set(sop.crop_or_forest_type for sop in self.sops))
        
        return {
            "regions": regions,
            "domains": domains,
            "categories": categories,
            "crop_types": crop_types
        }


# Global vector store instance
vector_store = VectorStore()
