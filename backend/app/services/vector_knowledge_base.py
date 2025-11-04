"""
Vector Knowledge Base for Pain Management
Uses PostgreSQL with pgvector for storing and retrieving pain management knowledge
"""

import json
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from datetime import datetime
import asyncpg
from openai import OpenAI
from app.core.config import settings


class VectorKnowledgeBase:
    """
    Manages vector database for pain management knowledge retrieval
    """
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.embedding_model = "text-embedding-3-small"
        self.db_config = {
            "host": settings.postgres_host,
            "port": settings.postgres_port,
            "user": settings.postgres_user,
            "password": settings.postgres_password,
            "database": settings.postgres_db
        }
        self.pool = None
    
    async def initialize(self):
        """Initialize database connection and create tables if needed"""
        
        self.pool = await asyncpg.create_pool(**self.db_config)
        
        # Create pgvector extension if not exists
        async with self.pool.acquire() as conn:
            await conn.execute('CREATE EXTENSION IF NOT EXISTS vector')
            
            # Create knowledge base tables
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS pain_knowledge (
                    id SERIAL PRIMARY KEY,
                    category VARCHAR(100),
                    subcategory VARCHAR(100),
                    title VARCHAR(500),
                    content TEXT,
                    metadata JSONB,
                    embedding vector(1536),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create index for vector similarity search
            await conn.execute('''
                CREATE INDEX IF NOT EXISTS pain_knowledge_embedding_idx 
                ON pain_knowledge USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100)
            ''')
            
            # Create pain profiles table for storing patient profiles
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS patient_profiles (
                    id SERIAL PRIMARY KEY,
                    session_id VARCHAR(100) UNIQUE,
                    profile_data JSONB,
                    mechanism VARCHAR(50),
                    severity_level VARCHAR(50),
                    embedding vector(1536),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create similar cases table
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS similar_cases (
                    id SERIAL PRIMARY KEY,
                    case_description TEXT,
                    pain_pattern JSONB,
                    successful_treatments JSONB,
                    outcome TEXT,
                    embedding vector(1536),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding vector for text using OpenAI"""
        
        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Error generating embedding: {str(e)}")
            return [0.0] * 1536  # Return zero vector as fallback
    
    async def search_knowledge(
        self,
        query: str,
        category: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search knowledge base for relevant information
        
        Args:
            query: Search query text
            category: Optional category filter
            limit: Maximum number of results
        
        Returns:
            List of relevant knowledge items with similarity scores
        """
        
        # Generate embedding for query
        query_embedding = self.generate_embedding(query)
        query_embedding_str = str(query_embedding)
        
        async with self.pool.acquire() as conn:
            # Build query with optional category filter
            if category:
                results = await conn.fetch('''
                    SELECT 
                        id,
                        category,
                        subcategory,
                        title,
                        content,
                        metadata,
                        1 - (embedding <=> $1::vector) as similarity
                    FROM pain_knowledge
                    WHERE category = $2
                    ORDER BY embedding <=> $1::vector
                    LIMIT $3
                ''', query_embedding_str, category, limit)
            else:
                results = await conn.fetch('''
                    SELECT 
                        id,
                        category,
                        subcategory,
                        title,
                        content,
                        metadata,
                        1 - (embedding <=> $1::vector) as similarity
                    FROM pain_knowledge
                    ORDER BY embedding <=> $1::vector
                    LIMIT $2
                ''', query_embedding_str, limit)
            
            return [dict(r) for r in results]
    
    async def find_similar_cases(
        self,
        pain_profile: Dict[str, Any],
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Find similar patient cases based on pain profile
        
        Args:
            pain_profile: Patient's pain profile data
            limit: Maximum number of similar cases
        
        Returns:
            List of similar cases with successful treatments
        """
        
        # Create profile summary for embedding
        profile_summary = self._create_profile_summary(pain_profile)
        profile_embedding = self.generate_embedding(profile_summary)
        profile_embedding_str = str(profile_embedding)
        
        async with self.pool.acquire() as conn:
            results = await conn.fetch('''
                SELECT 
                    case_description,
                    pain_pattern,
                    successful_treatments,
                    outcome,
                    1 - (embedding <=> $1::vector) as similarity
                FROM similar_cases
                WHERE 1 - (embedding <=> $1::vector) > 0.7
                ORDER BY embedding <=> $1::vector
                LIMIT $2
            ''', profile_embedding_str, limit)
            
            return [dict(r) for r in results]
    
    async def get_treatment_recommendations(
        self,
        mechanism: str,
        severity_indicators: Dict[str, Any],
        triggers: List[str],
        relief_factors: List[str]
    ) -> Dict[str, Any]:
        """
        Get evidence-based treatment recommendations from knowledge base
        
        Args:
            mechanism: Pain mechanism type
            severity_indicators: Severity assessment data
            triggers: List of pain triggers
            relief_factors: List of relief factors
        
        Returns:
            Structured treatment recommendations with evidence
        """
        
        # Build search queries for different aspects
        queries = {
            "mechanism_treatment": f"treatment for {mechanism} pain management strategies",
            "severity_management": f"managing {severity_indicators.get('sensitization', '')} sensitization {severity_indicators.get('chronicity', '')} pain",
            "trigger_management": f"managing pain triggered by {', '.join(triggers[:3]) if triggers else 'stress'}",
            "enhancing_relief": f"enhancing {', '.join(relief_factors[:3]) if relief_factors else 'pain relief'}"
        }
        
        recommendations = {}
        
        for key, query in queries.items():
            results = await self.search_knowledge(query, limit=3)
            if results:
                recommendations[key] = [
                    {
                        "title": r["title"],
                        "content": r["content"],
                        "evidence_level": r.get("metadata", {}).get("evidence_level", "moderate"),
                        "similarity": r["similarity"]
                    }
                    for r in results
                ]
        
        return recommendations
    
    async def store_patient_profile(
        self,
        session_id: str,
        profile_data: Dict[str, Any]
    ):
        """
        Store patient profile in vector database for future reference
        
        Args:
            session_id: Unique session identifier
            profile_data: Complete patient profile data
        """
        
        # Create profile summary for embedding
        profile_summary = self._create_profile_summary(profile_data)
        profile_embedding = self.generate_embedding(profile_summary)
        
        mechanism = profile_data.get("mechanism_analysis", {}).get("primary", "unknown")
        severity = profile_data.get("severity_indicators", {}).get("sensitization", "unknown")
        
        async with self.pool.acquire() as conn:
            await conn.execute('''
                INSERT INTO patient_profiles (session_id, profile_data, mechanism, severity_level, embedding)
                VALUES ($1, $2, $3, $4, $5::vector)
                ON CONFLICT (session_id) 
                DO UPDATE SET 
                    profile_data = $2,
                    mechanism = $3,
                    severity_level = $4,
                    embedding = $5::vector,
                    created_at = CURRENT_TIMESTAMP
            ''', session_id, json.dumps(profile_data), mechanism, severity, str(profile_embedding))
    
    def _create_profile_summary(self, profile_data: Dict[str, Any]) -> str:
        """Create text summary of profile for embedding generation"""
        
        raw_data = profile_data.get("raw_data", {})
        mechanism = profile_data.get("mechanism_analysis", {})
        severity = profile_data.get("severity_indicators", {})
        
        summary_parts = []
        
        # Add basic pain pattern
        if raw_data.get("location"):
            summary_parts.append(f"Pain location: {raw_data['location']}")
        if raw_data.get("duration"):
            summary_parts.append(f"Duration: {raw_data['duration']}")
        if raw_data.get("spread"):
            summary_parts.append(f"Spread pattern: {raw_data['spread']}")
        if raw_data.get("quality"):
            qualities = raw_data['quality'] if isinstance(raw_data['quality'], list) else [raw_data['quality']]
            summary_parts.append(f"Quality: {', '.join(qualities)}")
        
        # Add mechanism info
        if mechanism.get("primary"):
            summary_parts.append(f"Pain mechanism: {mechanism['primary']}")
        
        # Add severity info
        if severity.get("sensitization"):
            summary_parts.append(f"Sensitization level: {severity['sensitization']}")
        if severity.get("chronicity"):
            summary_parts.append(f"Chronicity: {severity['chronicity']}")
        
        # Add modulating factors
        if raw_data.get("stress_impact"):
            summary_parts.append("Stress worsens pain")
        if raw_data.get("sleep_impact"):
            summary_parts.append("Sleep affects pain")
        
        return ". ".join(summary_parts)
    
    async def populate_knowledge_base(self):
        """
        Populate knowledge base with pain management content
        This would typically be run once to seed the database
        """
        
        knowledge_items = [
            # Neuropathic pain management
            {
                "category": "treatment",
                "subcategory": "neuropathic",
                "title": "First-line treatments for neuropathic pain",
                "content": "Evidence supports gabapentinoids, SNRIs, and tricyclic antidepressants as first-line treatments. Topical agents like lidocaine or capsaicin may help for localized pain. Combination therapy often more effective than monotherapy.",
                "metadata": {"evidence_level": "high", "source": "IASP Guidelines 2023"}
            },
            {
                "category": "treatment",
                "subcategory": "neuropathic",
                "title": "Desensitization techniques for nerve pain",
                "content": "Gradual desensitization through controlled exposure to non-painful stimuli. Start with textures adjacent to painful area, progress slowly. Mirror therapy effective for unilateral pain. Graded motor imagery for complex regional pain.",
                "metadata": {"evidence_level": "moderate", "source": "Clinical Practice"}
            },
            
            # Nociplastic pain management
            {
                "category": "treatment",
                "subcategory": "nociplastic",
                "title": "Central sensitization management strategies",
                "content": "Pain neuroscience education crucial for understanding. Cognitive-behavioral therapy addresses pain catastrophizing. Gradual exercise with pacing prevents flares. Stress reduction through mindfulness shows significant benefits.",
                "metadata": {"evidence_level": "high", "source": "Systematic Review 2024"}
            },
            {
                "category": "treatment",
                "subcategory": "nociplastic",
                "title": "Sleep optimization for pain reduction",
                "content": "Sleep hygiene fundamentals: consistent schedule, cool dark room, limit screens. CBT-I effective for chronic pain patients. Address pain-related sleep positions. Consider melatonin timing. Sleep quality more important than duration.",
                "metadata": {"evidence_level": "high", "source": "Sleep Medicine Reviews"}
            },
            
            # Self-management strategies
            {
                "category": "self_management",
                "subcategory": "pacing",
                "title": "Activity pacing for chronic pain",
                "content": "Break activities into manageable chunks. Use time-based not symptom-based pacing initially. Plan rest before fatigue. Gradually increase baseline. Keep activity diary to identify patterns. Avoid boom-bust cycles.",
                "metadata": {"evidence_level": "moderate", "source": "Occupational Therapy Guidelines"}
            },
            {
                "category": "self_management",
                "subcategory": "stress",
                "title": "Stress management techniques for pain",
                "content": "Diaphragmatic breathing activates parasympathetic response. Progressive muscle relaxation reduces muscle tension. Mindfulness meditation changes pain perception. Regular practice more effective than PRN use. Start with 5-10 minutes daily.",
                "metadata": {"evidence_level": "high", "source": "Pain Psychology Research"}
            },
            
            # Movement and exercise
            {
                "category": "exercise",
                "subcategory": "graded_exposure",
                "title": "Graded exposure therapy for movement fear",
                "content": "Identify feared movements through fear-avoidance questionnaire. Create hierarchy from least to most feared. Start with imagination, progress to actual movement. Pair with breathing techniques. Challenge catastrophic thoughts about movement.",
                "metadata": {"evidence_level": "high", "source": "Physical Therapy Reviews"}
            },
            {
                "category": "exercise",
                "subcategory": "general",
                "title": "Safe exercise principles for chronic pain",
                "content": "Start low and go slow principle. Warm-up essential for sensitized nervous system. Mix aerobic, strength, and flexibility. Water-based exercise for high sensitivity. Movement quality over quantity. Enjoyment improves adherence.",
                "metadata": {"evidence_level": "moderate", "source": "Exercise Medicine Guidelines"}
            }
        ]
        
        async with self.pool.acquire() as conn:
            for item in knowledge_items:
                # Generate embedding for the content
                full_text = f"{item['title']}. {item['content']}"
                embedding = self.generate_embedding(full_text)
                
                # Insert into database - convert embedding to string format
                await conn.execute('''
                    INSERT INTO pain_knowledge (category, subcategory, title, content, metadata, embedding)
                    VALUES ($1, $2, $3, $4, $5, $6::vector)
                ''', item['category'], item['subcategory'], item['title'], 
                    item['content'], json.dumps(item['metadata']), str(embedding))
    
    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()


# Singleton instance
_knowledge_base = None

async def get_knowledge_base() -> VectorKnowledgeBase:
    """Get or create knowledge base instance"""
    global _knowledge_base
    if _knowledge_base is None:
        _knowledge_base = VectorKnowledgeBase()
        await _knowledge_base.initialize()
    return _knowledge_base


__all__ = ["VectorKnowledgeBase", "get_knowledge_base"]
