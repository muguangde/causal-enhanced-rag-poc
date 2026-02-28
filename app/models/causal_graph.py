"""
Causal RAG PoC - Causal Graph Model
"""

from typing import Dict, List, Optional, Set, Any
from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime
import networkx as nx


class ConfidenceLevel(int, Enum):
    """Six-level confidence system with causal extension"""
    CAUSAL_PENDING = 0  # 因果待定：方向已识别但效应量未估计
    VERIFIED_ERROR = 1  # 验证错误：因果方向错误或混杂未控制
    UNDETERMINED = 2   # 无法判定：因果图存在环或未识别路径
    PENDING = 3        # 待验证：存在潜在混杂，需要更多干预数据
    VERIFIED_CORRECT = 4  # 验证正确：通过观察数据与因果图一致性检验
    ABSOLUTE_CORRECT = 5  # 绝对正确：通过干预实验或后门准则验证


class NodeType(str, Enum):
    """Node variable types"""
    CONTINUOUS = "continuous"
    CATEGORICAL = "categorical"
    BINARY = "binary"
    ORDINAL = "ordinal"


class EdgeType(str, Enum):
    """Edge types in causal graph"""
    DIRECTED = "directed"  # Direct causation
    BIDIRECTED = "bidirected"  # Unobserved confounder


class ThermodynamicParams(BaseModel):
    """Thermodynamic parameters for brain-like knowledge evolution"""
    query_frequency: int = 0
    last_accessed: Optional[datetime] = None
    energy_level: float = 1.0
    entropy: float = 0.0


class CausalNode(BaseModel):
    """Node in causal graph"""
    id: str
    name: str
    type: NodeType = NodeType.CONTINUOUS
    domain: List[Any] = Field(default_factory=list)
    description: str = ""
    confidence_level: ConfidenceLevel = ConfidenceLevel.PENDING
    thermodynamic: ThermodynamicParams = Field(default_factory=ThermodynamicParams)


class CausalEdge(BaseModel):
    """Edge in causal graph"""
    id: str
    source: str
    target: str
    type: EdgeType = EdgeType.DIRECTED
    strength: float = 1.0
    confidence_level: ConfidenceLevel = ConfidenceLevel.PENDING
    description: str = ""


class StructuralEquation(BaseModel):
    """Structural equation for a node"""
    node: str
    equation: str
    function_type: str = "linear"  # linear, logistic, nonlinear
    parameters: Dict[str, Any] = Field(default_factory=dict)


class CausalGraph(BaseModel):
    """Complete causal graph model"""
    id: str
    name: str
    version: str = "1.0.0"
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    nodes: List[CausalNode] = Field(default_factory=list)
    edges: List[CausalEdge] = Field(default_factory=list)
    structural_equations: List[StructuralEquation] = Field(default_factory=list)
    
    def get_node(self, node_id: str) -> Optional[CausalNode]:
        """Get node by ID"""
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None
    
    def get_parents(self, node_id: str) -> List[str]:
        """Get parent nodes (direct causes)"""
        parents = []
        for edge in self.edges:
            if edge.target == node_id and edge.type == EdgeType.DIRECTED:
                parents.append(edge.source)
        return parents
    
    def get_children(self, node_id: str) -> List[str]:
        """Get child nodes (direct effects)"""
        children = []
        for edge in self.edges:
            if edge.source == node_id and edge.type == EdgeType.DIRECTED:
                children.append(edge.target)
        return children
    
    def get_ancestors(self, node_id: str) -> Set[str]:
        """Get all ancestors recursively"""
        ancestors = set()
        parents = self.get_parents(node_id)
        for parent in parents:
            ancestors.add(parent)
            ancestors.update(self.get_ancestors(parent))
        return ancestors
    
    def get_descendants(self, node_id: str) -> Set[str]:
        """Get all descendants recursively"""
        descendants = set()
        children = self.get_children(node_id)
        for child in children:
            descendants.add(child)
            descendants.update(self.get_descendants(child))
        return descendants
    
    def to_networkx(self) -> nx.DiGraph:
        """Convert to NetworkX DiGraph"""
        G = nx.DiGraph()
        
        for node in self.nodes:
            G.add_node(node.id, **node.model_dump())
        
        for edge in self.edges:
            if edge.type == EdgeType.DIRECTED:
                G.add_edge(edge.source, edge.target, **edge.model_dump())
        
        return G
    
    def has_cycle(self) -> bool:
        """Check if graph has cycles"""
        G = self.to_networkx()
        try:
            nx.find_cycle(G)
            return True
        except nx.NetworkXNoCycle:
            return False
    
    def get_structural_equation(self, node_id: str) -> Optional[StructuralEquation]:
        """Get structural equation for a node"""
        for eq in self.structural_equations:
            if eq.node == node_id:
                return eq
        return None


class InterventionResult(BaseModel):
    """Result of an intervention query"""
    query: str
    intervention: Dict[str, Any]  # do(X=x)
    outcome: str
    result_distribution: Dict[str, float]
    adjustment_set: List[str] = Field(default_factory=list)
    causal_path: List[str] = Field(default_factory=list)
    confidence: float = 0.0
    explanation: str = ""


class CounterfactualResult(BaseModel):
    """Result of a counterfactual query"""
    query: str
    evidence: Dict[str, Any]  # Observed facts
    counterfactual: Dict[str, Any]  # What if scenario
    outcome: str
    probability: float
    missing_variables: List[str] = Field(default_factory=list)
    optimization_suggestions: List[str] = Field(default_factory=list)
    explanation: str = ""
