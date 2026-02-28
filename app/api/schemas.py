"""
Causal RAG PoC - API Schemas
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum


class QueryType(str, Enum):
    INTERVENTION = "intervention"
    COUNTERFACTUAL = "counterfactual"
    OBSERVATION = "observation"


class CausalQueryRequest(BaseModel):
    """Request for causal query"""
    query_type: QueryType
    treatment: Optional[str] = None
    treatment_value: Optional[Any] = None
    outcome: str
    evidence: Optional[Dict[str, Any]] = None
    method: str = "auto"  # backdoor, frontdoor, auto


class CausalQueryResponse(BaseModel):
    """Response for causal query"""
    query: str
    result: Dict[str, Any]
    causal_path: List[str]
    confidence: float
    explanation: str
    adjustment_set: List[str] = Field(default_factory=list)


class BuildGraphRequest(BaseModel):
    """Request to build causal graph from documents"""
    documents: List[str]
    domain: str = "general"


class BuildGraphResponse(BaseModel):
    """Response for graph building"""
    graph_id: str
    name: str
    node_count: int
    edge_count: int
    message: str


class CounterfactualRequest(BaseModel):
    """Request for counterfactual analysis"""
    evidence: Dict[str, Any]
    counterfactual_vars: Dict[str, Any]
    outcome: str


class CounterfactualResponse(BaseModel):
    """Response for counterfactual query"""
    query: str
    evidence: Dict[str, Any]
    counterfactual: Dict[str, Any]
    outcome: str
    probability: float
    missing_variables: List[str] = Field(default_factory=list)
    optimization_suggestions: List[str] = Field(default_factory=list)
    explanation: str


class ErrorAnalysisRequest(BaseModel):
    """Request for error analysis"""
    task_context: Dict[str, Any]
    error_info: Dict[str, Any]


class ErrorAnalysisResponse(BaseModel):
    """Response for error analysis"""
    result: CounterfactualResponse
    graph_updated: bool
    added_variables: List[str] = Field(default_factory=list)


class GraphInfoResponse(BaseModel):
    """Response for graph info"""
    id: str
    name: str
    version: str
    node_count: int
    edge_count: int
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    graph_loaded: bool
