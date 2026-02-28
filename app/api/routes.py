"""
Causal RAG PoC - API Routes
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException
from loguru import logger

from ..models.causal_graph import (
    CausalGraph, CausalNode, CausalEdge,
    InterventionResult, CounterfactualResult,
)
from ..models.knowledge_unit import KnowledgeUnit, KnowledgeBase
from ..services.causal_builder import CausalKnowledgeBuilder
from ..services.reasoning_engine import CausalReasoningEngine
from ..services.counterfactual_learner import (
    CounterfactualLearner,
    CounterfactualReasoner,
    ThermodynamicEvolver
)
from .schemas import (
    CausalQueryRequest,
    CausalQueryResponse,
    BuildGraphRequest,
    BuildGraphResponse,
    CounterfactualRequest,
    CounterfactualResponse,
    AnalyzeErrorRequest,
    AnalyzeErrorResponse,
)


router = APIRouter(prefix="/api/v1")

# In-memory storage for PoC
_graphs: Dict[str, CausalGraph] = {}
_knowledge_bases: Dict[str, KnowledgeBase] = {}
_reasoning_engines: Dict[str, CausalReasoningEngine] = {}
_counterfactual_learners: Dict[str, CounterfactualLearner] = {}
_thermodynamic_evolvers: Dict[str, ThermodynamicEvolver] = {}


@router.post("/graph/build", response_model=BuildGraphResponse)
async def build_causal_graph(request: BuildGraphRequest):
    """
    Build a causal graph from documents
    """
    try:
        builder = CausalKnowledgeBuilder()
        
        # Build graph
        graph = await builder.build_from_documents(
            documents=request.documents,
            domain=request.domain
        )
        
        # Store graph
        _graphs[graph.id] = graph
        
        # Create reasoning engine
        _reasoning_engines[graph.id] = CausalReasoningEngine(graph)
        
        # Create counterfactual learner
        _counterfactual_learners[graph.id] = CounterfactualLearner(graph)
        
        # Create thermodynamic evolver
        _thermodynamic_evolvers[graph.id] = ThermodynamicEvolver(graph)
        
        logger.info(f"Built causal graph: {graph.id}")
        
        return BuildGraphResponse(
            graph_id=graph.id,
            name=graph.name,
            node_count=len(graph.nodes),
            edge_count=len(graph.edges),
            message="Causal graph built successfully"
        )
    
    except Exception as e:
        logger.error(f"Failed to build causal graph: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/graph/{graph_id}")
async def get_causal_graph(graph_id: str):
    """Get causal graph by ID"""
    if graph_id not in _graphs:
        raise HTTPException(status_code=404, detail="Graph not found")
    
    graph = _graphs[graph_id]
    
    return {
        "id": graph.id,
        "name": graph.name,
        "nodes": [{"id": n.id, "name": n.name, "type": n.type.value} for n in graph.nodes],
        "edges": [{"source": e.source, "target": e.target, "type": e.type.value} for e in graph.edges]
    }


@router.post("/query/intervention", response_model=CausalQueryResponse)
async def execute_intervention_query(request: CausalQueryRequest):
    """
    Execute an intervention query: P(Y|do(X=x))
    """
    if request.query_type != "intervention":
        raise HTTPException(status_code=400, detail="Invalid query type")
    
    # Get the first available reasoning engine
    if not _reasoning_engines:
        raise HTTPException(status_code=400, detail="No causal graph available. Build one first.")
    
    engine = list(_reasoning_engines.values())[0]
    
    try:
        result = engine.query_intervention(
            treatment=request.treatment,
            treatment_value=request.treatment_value,
            outcome=request.outcome,
            method=request.method
        )
        
        # Record query for thermodynamic evolution
        graph_id = list(_reasoning_engines.keys())[0]
        evolver = _thermodynamic_evolvers.get(graph_id)
        if evolver:
            path = f"{request.treatment}->{request.outcome}"
            evolver.record_query(path)
        
        return CausalQueryResponse(
            query=result.query,
            result=result.result_distribution,
            causal_path=result.causal_path,
            adjustment_set=result.adjustment_set,
            confidence=result.confidence,
            explanation=result.explanation
        )
    
    except Exception as e:
        logger.error(f"Intervention query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/query/counterfactual", response_model=CounterfactualResponse)
async def execute_counterfactual_query(request: CounterfactualRequest):
    """
    Execute a counterfactual query
    """
    if not _counterfactual_learners:
        raise HTTPException(status_code=400, detail="No causal graph available")
    
    learner = list(_counterfactual_learners.values())[0]
    
    try:
        result = learner.reasoner.compute_counterfactual(
                evidence=request.evidence,
                counterfactual_vars=request.counterfactual,
                outcome=request.outcome
            )
        
        return CounterfactualResponse(
            query=result.query,
            evidence=result.evidence,
            counterfactual=result.counterfactual,
            outcome=result.outcome,
            probability=result.probability,
            missing_variables=result.missing_variables,
            suggestions=result.optimization_suggestions,
            explanation=result.explanation
        )
    
    except Exception as e:
        logger.error(f"Counterfactual query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/error/analyze", response_model=AnalyzeErrorResponse)
async def analyze_error(request: AnalyzeErrorRequest):
    """
    Analyze an error using counterfactual learning
    """
    if not _counterfactual_learners:
        raise HTTPException(status_code=400, detail="No causal graph available")
    
    learner = list(_counterfactual_learners.values())[0]
    
    try:
        result = learner.analyze_error(
            task_context=request.task_context,
            error_info=request.error_info
        )
        
        return AnalyzeErrorResponse(
            query=result.query,
            missing_variables=result.missing_variables,
            suggestions=result.optimization_suggestions,
            probability=result.probability,
            explanation=result.explanation
        )
    
    except Exception as e:
        logger.error(f"Error analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/graph/{graph_id}/evolve")
async def evolve_graph(graph_id: str):
    """
    Evolve the graph using thermodynamic principles
    """
    if graph_id not in _thermodynamic_evolvers:
        raise HTTPException(status_code=404, detail="Graph evolver not found")
    
    evolver = _thermodynamic_evolvers[graph_id]
    
    try:
        # Compute current free energy
        old_energy = evolver.compute_free_energy()
        
        # Evolve
        evolved_graph = evolver.evolve()
        
        # Compute new free energy
        new_energy = evolver.compute_free_energy()
        
        # Update stored graph
        _graphs[graph_id] = evolved_graph
        
        return {
            "message": "Graph evolved successfully",
            "old_free_energy": old_energy,
            "new_free_energy": new_energy,
            "energy_change": new_energy - old_energy
        }
    
    except Exception as e:
        logger.error(f"Graph evolution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "graphs": len(_graphs),
        "reasoning_engines": len(_reasoning_engines),
        "counterfactual_learners": len(_counterfactual_learners)
    }
