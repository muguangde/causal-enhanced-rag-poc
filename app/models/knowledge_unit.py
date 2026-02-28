"""
Causal RAG PoC - Knowledge Unit Model
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

from .causal_graph import ConfidenceLevel


class VerificationMethod(str, Enum):
    """Methods for knowledge verification"""
    DOCUMENT_VERIFIED = "document_verified"
    LOGICAL_VALIDATION = "logical_validation"
    INTERVENTION_TEST = "intervention_test"
    BACKDOOR_CRITERION = "backdoor_criterion"
    EXPERT_REVIEW = "expert_review"


class ConfidenceInfo(BaseModel):
    """Confidence information for knowledge unit"""
    level: ConfidenceLevel = ConfidenceLevel.PENDING
    verification_method: VerificationMethod = VerificationMethod.DOCUMENT_VERIFIED
    last_verified: Optional[datetime] = None
    verification_count: int = 0
    verifier: Optional[str] = None


class ThermodynamicInfo(BaseModel):
    """Thermodynamic parameters for knowledge evolution"""
    creation_time: datetime = Field(default_factory=datetime.now)
    access_count: int = 0
    last_access: Optional[datetime] = None
    energy: float = 1.0  # Gibbs free energy level
    entropy: float = 0.0  # Uncertainty level
    
    def compute_free_energy(self, temperature: float = 1.0) -> float:
        """
        Compute Gibbs free energy: G = H - TS
        H: information cost (complexity)
        S: entropy (uncertainty)
        T: temperature (activity level)
        """
        H = 1.0 - self.energy  # Higher energy = lower cost
        return H - temperature * self.entropy


class CausalInfo(BaseModel):
    """Causal information attached to knowledge"""
    related_nodes: List[str] = Field(default_factory=list)
    causal_path: str = ""
    intervention_support: bool = False
    effect_size: Optional[float] = None


class VectorEmbedding(BaseModel):
    """Vector embedding information"""
    model: str = "text-embedding-3-small"
    dimension: int = 1536
    vector: Optional[List[float]] = None
    stored_at: str = ""


class KnowledgeUnit(BaseModel):
    """Complete knowledge unit model"""
    id: str
    content: str
    source_doc: str = ""
    source_page: Optional[int] = None
    
    # Causal information
    causal_info: CausalInfo = Field(default_factory=CausalInfo)
    
    # Confidence system
    confidence: ConfidenceInfo = Field(default_factory=ConfidenceInfo)
    
    # Thermodynamic evolution
    thermodynamic: ThermodynamicInfo = Field(default_factory=ThermodynamicInfo)
    
    # Vector embedding
    embedding: VectorEmbedding = Field(default_factory=VectorEmbedding)
    
    # Metadata
    tags: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    def access(self):
        """Record an access event"""
        self.thermodynamic.access_count += 1
        self.thermodynamic.last_access = datetime.now()
        # Increase energy with access (neural plasticity)
        self.thermodynamic.energy = min(1.0, self.thermodynamic.energy + 0.01)
    
    def decay(self, decay_rate: float = 0.001):
        """Apply time-based decay (forgetting)"""
        self.thermodynamic.energy = max(0.1, self.thermodynamic.energy - decay_rate)
        self.thermodynamic.entropy = min(1.0, self.thermodynamic.entropy + decay_rate * 0.5)


class KnowledgeBase(BaseModel):
    """Knowledge base containing all knowledge units"""
    id: str
    name: str
    description: str = ""
    units: Dict[str, KnowledgeUnit] = Field(default_factory=dict)
    causal_graph_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    def add_unit(self, unit: KnowledgeUnit):
        """Add a knowledge unit"""
        self.units[unit.id] = unit
        self.updated_at = datetime.now()
    
    def get_unit(self, unit_id: str) -> Optional[KnowledgeUnit]:
        """Get a knowledge unit by ID"""
        unit = self.units.get(unit_id)
        if unit:
            unit.access()
        return unit
    
    def search_by_causal_path(self, path: str) -> List[KnowledgeUnit]:
        """Search knowledge by causal path"""
        results = []
        for unit in self.units.values():
            if path in unit.causal_info.causal_path:
                results.append(unit)
        return results
    
    def get_high_confidence_units(self, min_level: ConfidenceLevel = ConfidenceLevel.VERIFIED_CORRECT) -> List[KnowledgeUnit]:
        """Get units with confidence level >= min_level"""
        results = []
        for unit in self.units.values():
            if unit.confidence.level >= min_level:
                results.append(unit)
        return results
    
    def evolve(self, temperature: float = 1.0):
        """
        Evolve knowledge base using thermodynamic principles
        - Strengthen frequently accessed paths
        - Decay inactive knowledge
        """
        for unit in self.units.values():
            # Compute free energy
            free_energy = unit.thermodynamic.compute_free_energy(temperature)
            
            # Apply evolution rules
            if free_energy < 0:  # Low energy state - strengthen
                unit.thermodynamic.energy = min(1.0, unit.thermodynamic.energy + 0.01)
                unit.thermodynamic.entropy = max(0.0, unit.thermodynamic.entropy - 0.005)
            else:  # High energy state - decay
                unit.decay(0.001)
        
        self.updated_at = datetime.now()
