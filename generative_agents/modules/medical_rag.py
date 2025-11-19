"""Medical diagnosis RAG module using Milvus Lite"""

import json
import os
from typing import List, Dict, Any
import numpy as np
from pymilvus import MilvusClient
from sentence_transformers import SentenceTransformer

class MedicalRAG:
    def __init__(self, embedding_config: Dict[str, Any], data_path: str):
        """Initialize the Medical RAG system.
        
        Args:
            embedding_config: Configuration for the embedding model
            data_path: Base path for medical case data files
        """
        self.embedding_config = embedding_config
        
        # Ensure data directory exists
        self.data_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "medical_cases"))
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Set up file paths
        self.success_cases_path = os.path.join(self.data_dir, "success_cases.json")
        self.failure_cases_path = os.path.join(self.data_dir, "failure_cases.json")
        
        # Initialize Milvus Lite client with local database file
        self.db_path = os.path.join(self.data_dir, "medical_cases.db")
        self.client = MilvusClient(self.db_path)
        
        # Collection names
        self.success_collection_name = "medical_success_cases"
        self.failure_collection_name = "medical_failure_cases"
        
        # Initialize the embedding model
        self._model = SentenceTransformer('/data/lpz/conda_envs/MEDagent/model')
        
        # Setup collections and load data
        self._setup_collections()
        self._load_cases()

    def _setup_collections(self):
        """Setup Milvus Lite collections for medical cases."""
        # Get model output dimension
        dim = self._model.get_sentence_embedding_dimension()

        # Create success cases collection if not exists
        if not self.client.has_collection(self.success_collection_name):
            self.client.create_collection(
                collection_name=self.success_collection_name,
                dimension=dim,
                primary_field_name="case_id",
                vector_field_name="embedding",
                metric_type="COSINE"
            )

        # Create failure cases collection if not exists
        if not self.client.has_collection(self.failure_collection_name):
            self.client.create_collection(
                collection_name=self.failure_collection_name,
                dimension=dim,
                primary_field_name="case_id",
                vector_field_name="embedding",
                metric_type="COSINE"
            )

    def _get_embedding(self, text: str) -> List[float]:
        """Get embedding for text using the configured model.
        
        Args:
            text: The text to embed
            
        Returns:
            List[float]: The embedding vector
        """
        embedding = self._model.encode(text)
        return embedding.tolist()

    def _load_cases(self):
        """Load medical cases from JSON files and index them in Milvus Lite."""
        # Load success cases
        with open(self.success_cases_path, 'r', encoding='utf-8') as f:
            success_cases = json.load(f)['cases']
            
        # Load failure cases
        with open(self.failure_cases_path, 'r', encoding='utf-8') as f:
            failure_cases = json.load(f)['cases']

        # Insert success cases
        success_data = []
        for case in success_cases:
            # Create combined text for embedding
            text = f"症状：{case['symptoms']}\n诊断：{case['diagnosis']}\n治疗：{case['treatment']}\n备注：{case['notes']}"
            embedding = self._get_embedding(text)
            
            # Convert case_id to integer (remove 'S' prefix and convert to int)
            case_id = int(case['id'].replace('S', ''))
            
            # Create data entry
            success_data.append({
                "case_id": case_id,
                "text": text,
                "diagnosis": case['diagnosis'],
                "embedding": embedding
            })
        
        if success_data:
            self.client.insert(
                collection_name=self.success_collection_name,
                data=success_data
            )

        # Insert failure cases
        failure_data = []
        for case in failure_cases:
            # Create combined text for embedding
            text = f"症状：{case['symptoms']}\n错误诊断：{case['wrong_diagnosis']}\n正确诊断：{case['correct_diagnosis']}\n经验教训：{case['learning_points']}\n备注：{case['notes']}"
            embedding = self._get_embedding(text)
            
            # Convert case_id to integer (remove 'F' prefix and convert to int)
            case_id = int(case['id'].replace('F', ''))
            
            # Create data entry
            failure_data.append({
                "case_id": case_id,
                "text": text,
                "correct_diagnosis": case['correct_diagnosis'],
                "embedding": embedding
            })
        
        if failure_data:
            self.client.insert(
                collection_name=self.failure_collection_name,
                data=failure_data
            )

    def retrieve_relevant_cases(self, symptoms: str, top_k: int = 3) -> Dict[str, List[str]]:
        """Retrieve relevant medical cases based on symptoms using Milvus Lite.
        
        Args:
            symptoms: Patient's symptoms description
            top_k: Number of most relevant cases to retrieve
            
        Returns:
            Dictionary containing relevant success and failure cases
        """
        # Get symptom embedding
        query_embedding = self._get_embedding(symptoms)
        
        # Search in success cases
        success_results = self.client.search(
            collection_name=self.success_collection_name,
            data=[query_embedding],
            limit=top_k,
            output_fields=["text", "diagnosis"]
        )

        # Search in failure cases
        failure_results = self.client.search(
            collection_name=self.failure_collection_name,
            data=[query_embedding],
            limit=top_k,
            output_fields=["text", "correct_diagnosis"]
        )

        # Format results - Milvus returns a list of hits, where each hit contains a list of entities
        success_cases = []
        if success_results and len(success_results) > 0:
            for hit in success_results[0]:  # Get first query's results
                if "entity" in hit:
                    success_cases.append(hit["entity"].get("text", ""))

        failure_cases = []
        if failure_results and len(failure_results) > 0:
            for hit in failure_results[0]:  # Get first query's results
                if "entity" in hit:
                    failure_cases.append(hit["entity"].get("text", ""))

        return {
            'success_cases': success_cases,
            'failure_cases': failure_cases
        }

    def get_diagnostic_support(self, symptoms: str) -> Dict[str, Any]:
        """Get diagnostic support information based on symptoms.
        
        Args:
            symptoms: Patient's symptoms description
            
        Returns:
            Dictionary containing diagnostic support information
        """
        cases = self.retrieve_relevant_cases(symptoms)
        
        return {
            'relevant_cases': cases,
            'success_cases_count': len(cases['success_cases']),
            'failure_cases_count': len(cases['failure_cases'])
        }

    def __del__(self):
        """Cleanup Milvus Lite connection when object is destroyed."""
        try:
            self.client.close()
        except:
            pass