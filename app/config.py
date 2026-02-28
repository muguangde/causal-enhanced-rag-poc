"""
Causal RAG PoC - Configuration Management
"""

import os
from typing import Optional
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()


class LLMConfig(BaseModel):
    """LLM configuration"""
    provider: str = os.getenv("LLM_PROVIDER", "qwen")  # 使用千问
    api_key: str = os.getenv("LLM_API_KEY", "sk-0a2184255d00431eaf1684b6fae595c4")  # 千问API Key
    model: str = os.getenv("LLM_MODEL", "qwen-plus")  # 千问模型
    base_url: Optional[str] = os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")  # 华北接口
    temperature: float = 0.7
    max_tokens: int = 2000


class VectorStoreConfig(BaseModel):
    """Vector store configuration"""
    provider: str = os.getenv("VECTOR_STORE", "faiss")  # faiss or milvus
    milvus_host: str = os.getenv("MILVUS_HOST", "localhost")
    milvus_port: int = int(os.getenv("MILVUS_PORT", "19530"))
    collection_name: str = "causal_knowledge"
    embedding_dim: int = 1536


class GraphDBConfig(BaseModel):
    """Graph database configuration"""
    uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user: str = os.getenv("NEO4J_USER", "neo4j")
    password: str = os.getenv("NEO4J_PASSWORD", "password")


class DatabaseConfig(BaseModel):
    """PostgreSQL database configuration"""
    host: str = os.getenv("DB_HOST", "localhost")
    port: int = int(os.getenv("DB_PORT", "5432"))
    name: str = os.getenv("DB_NAME", "causal_rag")
    user: str = os.getenv("DB_USER", "postgres")
    password: str = os.getenv("DB_PASSWORD", "password")


class AppConfig(BaseModel):
    """Application configuration"""
    app_name: str = "Causal RAG PoC"
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    llm: LLMConfig = LLMConfig()
    vector_store: VectorStoreConfig = VectorStoreConfig()
    graph_db: GraphDBConfig = GraphDBConfig()
    database: DatabaseConfig = DatabaseConfig()


# Global config instance
config = AppConfig()
