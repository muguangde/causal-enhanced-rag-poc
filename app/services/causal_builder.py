"""
Causal RAG PoC - Causal Knowledge Builder Service
"""

from typing import List, Dict, Optional, Tuple, Set
from loguru import logger
import re

from ..models.causal_graph import (
    CausalGraph, CausalNode, CausalEdge, StructuralEquation,
    NodeType, EdgeType, ConfidenceLevel
)


class CausalKnowledgeBuilder:
    """
    Build causal knowledge from unstructured documents
    """
    
    # Causal keywords for pattern matching
    CAUSAL_PATTERNS = {
        "causes": [
            r"(\w+)导致(\w+)",
            r"(\w+)引起(\w+)",
            r"(\w+)使得(\w+)",
            r"(\w+)造成(\w+)",
            r"(\w+)引发(\w+)",
            r"(\w+)s*causes*(\w+)",
            r"(\w+)s*leadss*tos*(\w+)",
            r"(\w+)s*resultsins*(\w+)",
        ],
        "prevents": [
            r"(\w+)阻止(\w+)",
            r"(\w+)防止(\w+)",
            r"(\w+)避免(\w+)",
            r"(\w+)s*preventss*(\w+)",
            r"(\w+)s*avoidss*(\w+)",
        ],
        "influences": [
            r"(\w+)影响(\w+)",
            r"(\w+)作用于(\w+)",
            r"(\w+)s*affectss*(\w+)",
            r"(\w+)s*influencess*(\w+)",
        ]
    }
    
    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.extracted_variables: Dict[str, CausalNode] = {}
        self.extracted_relations: List[Tuple[str, str, str]] = []
    
    async def build_from_documents(
        self, 
        documents: List[str],
        domain: str = "general"
    ) -> CausalGraph:
        """
        Build causal graph from a list of documents
        
        Args:
            documents: List of document texts
            domain: Domain context (e.g., "hr", "finance", "medical")
        
        Returns:
            CausalGraph: Constructed causal graph
        """
        logger.info(f"Building causal graph from {len(documents)} documents")
        
        # Step 1: Extract variables
        variables = await self._extract_variables(documents, domain)
        logger.info(f"Extracted {len(variables)} variables")
        
        # Step 2: Identify causal relations
        relations = await self._identify_causal_relations(documents, variables)
        logger.info(f"Identified {len(relations)} causal relations")
        
        # Step 3: Build DAG
        graph = self._construct_dag(variables, relations)
        
        # Step 4: Detect confounders
        graph = await self._detect_confounders(graph, documents)
        
        # Step 5: Initialize structural equations
        graph = self._initialize_structural_equations(graph)
        
        # Step 6: Set initial confidence levels
        graph = self._set_initial_confidence(graph)
        
        return graph
    
    async def _extract_variables(
        self, 
        documents: List[str], 
        domain: str
    ) -> Dict[str, CausalNode]:
        """Extract variables from documents"""
        variables = {}
        
        # Pattern-based extraction
        for doc in documents:
            # Extract noun phrases that could be variables
            patterns = [
                r"([\u4e00-\u9fa5]{2,8})(?:是|为|有|包括)",  # Chinese
                r"(\w+(?:\s+\w+)?)(?:is|are|has|have|include)",  # English
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, doc)
                for match in matches:
                    var_name = match.strip()
                    if var_name and len(var_name) > 1:
                        if var_name not in variables:
                            variables[var_name] = CausalNode(
                                id=self._normalize_id(var_name),
                                name=var_name,
                                type=self._infer_variable_type(var_name, doc),
                                description=f"Extracted from document",
                                confidence_level=ConfidenceLevel.PENDING
                            )
        
        # LLM-based extraction (if available)
        if self.llm_client:
            llm_variables = await self._llm_extract_variables(documents, domain)
            variables.update(llm_variables)
        
        return variables
    
    async def _llm_extract_variables(
        self, 
        documents: List[str], 
        domain: str
    ) -> Dict[str, CausalNode]:
        """Use LLM to extract variables"""
        if not self.llm_client:
            return {}
        
        prompt = f"""
        Analyze the following documents and extract all variables that could be part of a causal model.
        Domain: {domain}
        
        Documents:
        {chr(10).join(documents[:3])}  # Limit to first 3 docs
        
        For each variable, provide:
        - name: Variable name
        - type: continuous/categorical/binary
        - description: Brief description
        
        Output in JSON format.
        """
        
        try:
            response = await self.llm_client.generate(prompt)
            # Parse response and create nodes
            # This is simplified - actual implementation would parse JSON
            return {}
        except Exception as e:
            logger.error(f"LLM variable extraction failed: {e}")
            return {}
    
    async def _identify_causal_relations(
        self,
        documents: List[str],
        variables: Dict[str, CausalNode]
    ) -> List[Tuple[str, str, str]]:
        """Identify causal relations between variables"""
        relations = []
        
        for doc in documents:
            for relation_type, patterns in self.CAUSAL_PATTERNS.items():
                for pattern in patterns:
                    matches = re.findall(pattern, doc, re.IGNORECASE)
                    for match in matches:
                        cause, effect = match
                        cause = cause.strip()
                        effect = effect.strip()
                        
                        # Check if both are known variables or similar
                        cause_id = self._find_similar_variable(cause, variables)
                        effect_id = self._find_similar_variable(effect, variables)
                        
                        if cause_id and effect_id:
                            relations.append((cause_id, effect_id, relation_type))
        
        return relations
    
    def _find_similar_variable(
        self, 
        name: str, 
        variables: Dict[str, CausalNode]
    ) -> Optional[str]:
        """Find similar variable by name"""
        name_lower = name.lower()
        name_normalized = self._normalize_id(name)
        
        # Exact match
        if name_normalized in variables:
            return name_normalized
        
        # Partial match
        for var_id, var in variables.items():
            if name_lower in var.name.lower() or var.name.lower() in name_lower:
                return var_id
        
        return None
    
    def _construct_dag(
        self,
        variables: Dict[str, CausalNode],
        relations: List[Tuple[str, str, str]]
    ) -> CausalGraph:
        """Construct DAG from variables and relations"""
        import uuid
        
        graph = CausalGraph(
            id=f"cg_{uuid.uuid4().hex[:8]}",
            name="Generated Causal Graph",
            nodes=list(variables.values())
        )
        
        edge_id = 0
        for cause, effect, relation_type in relations:
            edge = CausalEdge(
                id=f"e{edge_id}",
                source=cause,
                target=effect,
                type=EdgeType.DIRECTED,
                strength=1.0 if relation_type == "causes" else 0.7,
                description=f"Relation type: {relation_type}"
            )
            graph.edges.append(edge)
            edge_id += 1
        
        # Check for cycles and resolve
        if graph.has_cycle():
            logger.warning("Cycle detected in causal graph, attempting to resolve")
            graph = self._resolve_cycle(graph)
        
        return graph
    
    def _resolve_cycle(self, graph: CausalGraph) -> CausalGraph:
        """Resolve cycles in the graph"""
        # Simple strategy: remove edges that create cycles
        # More sophisticated methods could be implemented
        G = graph.to_networkx()
        
        try:
            cycles = list(nx.simple_cycles(G))
            for cycle in cycles:
                # Remove the last edge in the cycle
                if len(cycle) >= 2:
                    source = cycle[-1]
                    target = cycle[0]
                    graph.edges = [
                        e for e in graph.edges 
                        if not (e.source == source and e.target == target)
                    ]
                    logger.info(f"Removed cycle edge: {source} -> {target}")
        except Exception as e:
            logger.error(f"Cycle resolution failed: {e}")
        
        return graph
    
    async def _detect_confounders(
        self,
        graph: CausalGraph,
        documents: List[str]
    ) -> CausalGraph:
        """Detect potential confounders (unobserved common causes)"""
        # Look for bidirectional influences or common patterns
        confounder_patterns = [
            r"(\w+)和(\w+)都影响(\w+)",
            r"(\w+)和(\w+)共同作用于(\w+)",
            r"both\s+(\w+)\s+and\s+(\w+)\s+affect\s+(\w+)",
        ]
        
        for doc in documents:
            for pattern in confounder_patterns:
                matches = re.findall(pattern, doc, re.IGNORECASE)
                for match in matches:
                    if len(match) >= 3:
                        # Add bidirected edge indicating potential confounder
                        pass  # Implementation would add bidirected edges
        
        return graph
    
    def _initialize_structural_equations(self, graph: CausalGraph) -> CausalGraph:
        """Initialize structural equations for each node"""
        for node in graph.nodes:
            parents = graph.get_parents(node.id)
            
            if not parents:
                # Root node - only noise
                equation = StructuralEquation(
                    node=node.id,
                    equation=f"{node.id} = u_{node.id}",
                    function_type="identity",
                    parameters={"noise_variance": 1.0}
                )
            else:
                # Node with parents - linear combination
                parent_str = " + ".join([f"β_{p} * {p}" for p in parents])
                equation = StructuralEquation(
                    node=node.id,
                    equation=f"{node.id} = {parent_str} + u_{node.id}",
                    function_type="linear",
                    parameters={f"coef_{p}": 1.0 / len(parents) for p in parents}
                )
            
            graph.structural_equations.append(equation)
        
        return graph
    
    def _set_initial_confidence(self, graph: CausalGraph) -> CausalGraph:
        """Set initial confidence levels based on extraction method"""
        for node in graph.nodes:
            # Variables extracted from documents start as pending
            node.confidence_level = ConfidenceLevel.PENDING
        
        for edge in graph.edges:
            # Edges identified from patterns start as pending
            edge.confidence_level = ConfidenceLevel.PENDING
        
        return graph
    
    def _normalize_id(self, name: str) -> str:
        """Normalize variable name to ID"""
        return re.sub(r'[^a-zA-Z0-9_\u4e00-\u9fa5]', '_', name).lower()
    
    def _infer_variable_type(self, name: str, context: str) -> NodeType:
        """Infer variable type from name and context"""
        # Simple heuristics
        binary_keywords = ["是否", "有无", "是否", "yes/no", "true/false", "binary"]
        categorical_keywords = ["类型", "类别", "等级", "type", "category", "level"]
        
        name_lower = name.lower()
        context_lower = context.lower()
        
        for kw in binary_keywords:
            if kw in name_lower or kw in context_lower:
                return NodeType.BINARY
        
        for kw in categorical_keywords:
            if kw in name_lower or kw in context_lower:
                return NodeType.CATEGORICAL
        
        return NodeType.CONTINUOUS


# Import nx for cycle detection
import networkx as nx
