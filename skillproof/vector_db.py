import os
from typing import Any, List, Optional
from pinecone import Pinecone

class VectorMemory:
    def __init__(self):
        self.pc = None
        self.index = None
        self._initialized = False
        self._init_error = "Not initialized"

    def _initialize(self, api_key: str):
        if not self._initialized and api_key:
            try:
                # Standardize key
                safe_key = str(api_key).strip()
                if not safe_key:
                    self._init_error = "API Key is empty after stripping"
                    return

                self.pc = Pinecone(api_key=safe_key)
                
                # Assumes the user has created an index named 'skillproof' in Pinecone
                # Dimensions for gemini-embedding-2 is 768
                self.index = self.pc.Index("skillproof")
                
                # Verify connection by fetching stats
                self.index.describe_index_stats()
                
                self._initialized = True
                self._init_error = ""
            except Exception as e:
                self._init_error = str(e)
                print(f"Pinecone Init Error: {e}")

    def store_assessment(self, candidate_id: str, embedding: List[float], metadata: dict, document: str, api_key: str):
        """Stores a candidate assessment vector and metadata in Pinecone."""
        self._initialize(api_key)
        if not self._initialized:
            raise RuntimeError(f"Vector DB not initialized. Reason: {self._init_error}")
            
        # Pinecone requires metadata to be dicts of strings/numbers
        safe_metadata = {
            "candidate_name": str(metadata.get("candidate_name", "Unknown")),
            "overall_score": float(metadata.get("overall_score", 0)),
            "top_skills": str(metadata.get("top_skills", "")),
            "document": document[:1000] # Store a snippet
        }
        
        self.index.upsert(
            vectors=[{
                "id": candidate_id,
                "values": embedding,
                "metadata": safe_metadata
            }]
        )

    def find_similar_candidates(self, embedding: List[float], api_key: str, n_results: int = 3) -> dict:
        """Finds top N similar past assessments using Pinecone."""
        self._initialize(api_key)
        if not self._initialized:
            raise RuntimeError(f"Vector DB not initialized. Reason: {self._init_error}")
            
        results = self.index.query(
            vector=embedding,
            top_k=n_results,
            include_metadata=True
        )
        
        # Format to match the expected return structure in app.py
        formatted_results = {'distances': [[]], 'metadatas': [[]]}
        for match in results['matches']:
            # Pinecone returns similarity score (1 is exact match). 
            # App logic expects distance, so we do 1 - score
            formatted_results['distances'][0].append(1 - match['score'])
            formatted_results['metadatas'][0].append(match['metadata'])
            
        return formatted_results

    def check_for_cheating(self, embedding: List[float], api_key: str, threshold: float = 0.98) -> Optional[str]:
        """Detects if an answer/profile is suspiciously similar to a previous one."""
        self._initialize(api_key)
        if not self._initialized:
            return None
            
        results = self.index.query(
            vector=embedding,
            top_k=1,
            include_metadata=True
        )
        
        if results['matches']:
            match = results['matches'][0]
            if match['score'] > threshold:
                return match['metadata'].get('candidate_name', 'Unknown')
        return None

# Singleton instance
memory = VectorMemory()
