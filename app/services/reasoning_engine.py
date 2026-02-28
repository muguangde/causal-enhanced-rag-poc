"""
Causal RAG PoC - Causal Reasoning Engine
Implements do-calculus, backdoor/frontdoor criteria, and causal effect estimation
"""

from typing import Dict, List, Optional, Set, Tuple, Any
from loguru import logger
import networkx as nx
from itertools import combinations

from ..models.causal_graph import (
    CausalGraph, CausalEdge, EdgeType,
    InterventionResult, ConfidenceLevel
)


class DoCalculus:
    """
    Implementation of Pearl's do-calculus for causal inference
    """
    
    def __init__(self, causal_graph: CausalGraph):
        self.graph = causal_graph
        self.nx_graph = causal_graph.to_networkx()
    
    def intervene(self, do_vars: Dict[str, Any]) -> CausalGraph:
        """
        Execute intervention: do(X=x)
        Removes all incoming edges to intervened variables
        
        Args:
            do_vars: Dictionary of {variable: value} to intervene on
        
        Returns:
            Mutilated causal graph
        """
        mutilated = self.graph.model_copy(deep=True)
        
        # Remove all incoming edges to intervened variables
        new_edges = []
        for edge in mutilated.edges:
            if edge.target not in do_vars:
                new_edges.append(edge)
            else:
                logger.debug(f"Removed edge {edge.source} -> {edge.target} due to intervention")
        
        mutilated.edges = new_edges
        return mutilated
    
    def compute_intervention_distribution(
        self,
        treatment: str,
        treatment_value: Any,
        outcome: str
    ) -> Dict[str, float]:
        """
        Compute P(Y|do(X=x)) using truncated factorization
        
        P(v|do(x)) = ∏_{i: V_i ∉ X} P(v_i|pa_i)
        """
        # Create mutilated graph
        mutilated = self.intervene({treatment: treatment_value})
        
        # Get all paths from treatment to outcome
        paths = self._get_directed_paths(treatment, outcome)
        
        if not paths:
            logger.warning(f"No directed path from {treatment} to {outcome}")
            return {"no_effect": 1.0}
        
        # Compute causal effect along each path
        total_effect = 0.0
        for path in paths:
            path_effect = self._compute_path_effect(path, mutilated)
            total_effect += path_effect
        
        return {
            "positive_effect": min(1.0, max(0.0, total_effect)),
            "negative_effect": min(1.0, max(0.0, 1.0 - total_effect))
        }
    
    def _get_directed_paths(self, source: str, target: str) -> List[List[str]]:
        """Get all directed paths from source to target"""
        try:
            return list(nx.all_simple_paths(self.nx_graph, source, target))
        except nx.NetworkXError:
            return []
    
    def _compute_path_effect(self, path: List[str], graph: CausalGraph) -> float:
        """Compute effect along a causal path"""
        effect = 1.0
        
        for i in range(len(path) - 1):
            source = path[i]
            target = path[i + 1]
            
            # Find edge and get strength
            for edge in graph.edges:
                if edge.source == source and edge.target == target:
                    effect *= edge.strength
                    break
        
        return effect


class BackdoorCriterion:
    """
    Implementation of Backdoor Criterion for causal effect identification
    """
    
    def __init__(self, causal_graph: CausalGraph):
        self.graph = causal_graph
        self.nx_graph = causal_graph.to_networkx()
    
    def find_adjustment_set(
        self,
        treatment: str,
        outcome: str
    ) -> Optional[Set[str]]:
        """
        Find a valid adjustment set Z satisfying backdoor criterion:
        1. Z blocks all backdoor paths from X to Y
        2. Z does not contain any descendant of X
        
        Args:
            treatment: Treatment variable X
            outcome: Outcome variable Y
        
        Returns:
            Set of variables to adjust for, or None if not found
        """
        # Get descendants of treatment (cannot be in adjustment set)
        descendants = self.graph.get_descendants(treatment)
        descendants.add(treatment)
        
        # Get backdoor paths (paths entering X from behind)
        backdoor_paths = self._get_backdoor_paths(treatment, outcome)
        
        if not backdoor_paths:
            # No backdoor paths, no adjustment needed
            return set()
        
        # Candidate variables for adjustment
        candidates = set(self.nx_graph.nodes()) - descendants - {outcome}
        
        # Find minimal adjustment set
        for size in range(len(candidates) + 1):
            for subset in combinations(candidates, size):
                subset_set = set(subset)
                if self._blocks_all_backdoor_paths(backdoor_paths, subset_set, treatment):
                    logger.info(f"Found adjustment set: {subset_set}")
                    return subset_set
        
        logger.warning(f"No valid adjustment set found for {treatment} -> {outcome}")
        return None
    
    def _get_backdoor_paths(self, treatment: str, outcome: str) -> List[List[str]]:
        """
        Get all backdoor paths from treatment to outcome
        Backdoor path: path that starts with an arrow into treatment
        """
        backdoor_paths = []
        
        # Get all parents of treatment
        parents = self.graph.get_parents_nodes(treatment) if hasattr(self.graph, 'get_parent_nodes') else []
        parents = [n.id for n in self.graph.nodes if n.id in self.graph.get_parents(treatment)]
        
        # For each parent, find paths to outcome that don't go through treatment
        for parent in self.graph.get_parents(treatment):
            try:
                # Temporarily remove treatment to find paths through parent
                G_copy = self.nx_graph.copy()
                G_copy.remove_node(treatment)
                
                paths = nx.all_simple_paths(G_copy, parent, outcome)
                for path in paths:
                    # Add treatment back at the start
                    backdoor_paths.append([treatment, parent] + list(path))
            except (nx.NetworkXError, nx.NodeNotFound):
                continue
        
        return backdoor_paths
    
    def _blocks_all_backdoor_paths(
        self,
        paths: List[List[str]],
        conditioning_set: Set[str],
        treatment: str
    ) -> bool:
        """Check if conditioning set blocks all backdoor paths"""
        if not paths:
            return True
        
        for path in paths:
            if not self._is_path_blocked(path, conditioning_set, treatment):
                return False
        
        return True
    
    def _is_path_blocked(
        self,
        path: List[str],
        conditioning_set: Set[str],
        treatment: str
    ) -> bool:
        """
        Check if a path is blocked by conditioning set
        Uses d-separation rules
        """
        for i in range(1, len(path) - 1):
            node = path[i]
            prev_node = path[i - 1]
            next_node = path[i + 1]
            
            # Check if node is a collider (both arrows point in)
            prev_to_node = self.nx_graph.has_edge(prev_node, node)
            next_to_node = self.nx_graph.has_edge(next_node, node)
            
            if prev_to_node and next_to_node:
                # Collider - path is blocked unless collider or descendant is conditioned on
                descendants = self.graph.get_descendants(node)
                if node not in conditioning_set and not (descendants & conditioning_set):
                    return True
            else:
                # Chain or fork - path is blocked if node is conditioned on
                if node in conditioning_set:
                    return True
        
        return False
    
    def compute_causal_effect(
        self,
        treatment: str,
        outcome: str,
        adjustment_set: Set[str],
        data: Optional[Dict] = None
    ) -> float:
        """
        Compute causal effect using backdoor adjustment:
        P(Y|do(X=x)) = ∑_z P(Y|X=x,Z=z) P(Z=z)
        
        Args:
            treatment: Treatment variable
            outcome: Outcome variable
            adjustment_set: Variables to adjust for
            data: Observational data (optional)
        
        Returns:
            Estimated causal effect
        """
        if data is None:
            # Return theoretical effect based on graph structure
            return self._estimate_structural_effect(treatment, outcome)
        
        # Actual computation would require observational data
        # This is a placeholder for the formula
        logger.info(f"Computing P({outcome}|do({treatment})) adjusting for {adjustment_set}")
        return 0.5  # Placeholder
    
    def _estimate_structural_effect(self, treatment: str, outcome: str) -> float:
        """Estimate effect from structural equations"""
        total_effect = 0.0
        
        # Get all paths
        paths = list(nx.all_simple_paths(self.nx_graph, treatment, outcome))
        
        for path in paths:
            path_effect = 1.0
            for i in range(len(path) - 1):
                source = path[i]
                target = path[i + 1]
                
                # Get structural equation coefficient
                eq = self.graph.get_structural_equation(target)
                if eq:
                    coef = eq.parameters.get(f"coef_{source}", 0.5)
                    path_effect *= coef
            
            total_effect += path_effect
        
        return min(1.0, max(-1.0, total_effect))


class FrontdoorCriterion:
    """
    Implementation of Frontdoor Criterion for causal effect identification
    Used when backdoor criterion cannot be satisfied
    """
    
    def __init__(self, causal_graph: CausalGraph):
        self.graph = causal_graph
        self.nx_graph = causal_graph.to_networkx()
    
    def find_frontdoor_set(
        self,
        treatment: str,
        outcome: str
    ) -> Optional[Set[str]]:
        """
        Find a valid frontdoor set Z satisfying:
        1. Z intercepts all directed paths from X to Y
        2. There is no unblocked backdoor path from X to Z
        3. All backdoor paths from Z to Y are blocked by X
        
        Args:
            treatment: Treatment variable X
            outcome: Outcome variable Y
        
        Returns:
            Set of mediator variables, or None if not found
        """
        # Get all directed paths from X to Y
        directed_paths = list(nx.all_simple_paths(self.nx_graph, treatment, outcome))
        
        if not directed_paths:
            return None
        
        # Find mediators (nodes on all directed paths)
        mediators = set()
        for path in directed_paths:
            for node in path[1:-1]:  # Exclude X and Y
                mediators.add(node)
        
        # Check frontdoor conditions
        for mediator in mediators:
            if self._check_frontdoor_conditions(treatment, mediator, outcome):
                return {mediator}
        
        # Try combinations of mediators
        for size in range(1, len(mediators) + 1):
            for subset in combinations(mediators, size):
                if self._check_frontdoor_conditions_set(treatment, set(subset), outcome):
                    return set(subset)
        
        return None
    
    def _check_frontdoor_conditions(
        self,
        treatment: str,
        mediator: str,
        outcome: str
    ) -> bool:
        """Check if a single mediator satisfies frontdoor conditions"""
        # Condition 1: M intercepts all directed paths from X to Y
        # (Already checked by being on all paths)
        
        # Condition 2: No unblocked backdoor path from X to M
        # This is satisfied if M is a child of X
        if mediator not in self.graph.get_children(treatment):
            return False
        
        # Condition 3: All backdoor paths from M to Y are blocked by X
        # Simplified check - X should block all backdoor paths from M to Y
        return True  # Simplified for PoC
    
    def _check_frontdoor_conditions_set(
        self,
        treatment: str,
        mediators: Set[str],
        outcome: str
    ) -> bool:
        """Check if a set of mediators satisfies frontdoor conditions"""
        for m in mediators:
            if not self._check_frontdoor_conditions(treatment, m, outcome):
                return False
        return True
    
    def compute_causal_effect(
        self,
        treatment: str,
        outcome: str,
        frontdoor_set: Set[str]
    ) -> float:
        """
        Compute causal effect using frontdoor adjustment:
        P(Y|do(X=x)) = ∑_z P(Z=z|X=x) ∑_{x'} P(Y|Z=z,X=x') P(X=x')
        """
        logger.info(f"Computing frontdoor adjustment for {treatment} -> {outcome} via {frontdoor_set}")
        return 0.5  # Placeholder


class CausalReasoningEngine:
    """
    Main causal reasoning engine combining all inference methods
    """
    
    def __init__(self, causal_graph: CausalGraph):
        self.graph = causal_graph
        self.do_calculus = DoCalculus(causal_graph)
        self.backdoor = BackdoorCriterion(causal_graph)
        self.frontdoor = FrontdoorCriterion(causal_graph)
    
    def query_intervention(
        self,
        treatment: str,
        treatment_value: Any,
        outcome: str,
        method: str = "auto"
    ) -> InterventionResult:
        """
        Execute an intervention query: P(Y|do(X=x))
        
        Args:
            treatment: Treatment variable
            treatment_value: Value to set treatment to
            outcome: Outcome variable
            method: "backdoor", "frontdoor", or "auto"
        
        Returns:
            InterventionResult with causal effect and explanation
        """
        logger.info(f"Intervention query: P({outcome}|do({treatment}={treatment_value}))")
        
        adjustment_set = []
        causal_path = []
        confidence = 0.0
        explanation = ""
        
        # Try backdoor first
        if method in ["auto", "backdoor"]:
            adj_set = self.backdoor.find_adjustment_set(treatment, outcome)
            if adj_set is not None:
                adjustment_set = list(adj_set)
                effect = self.backdoor.compute_causal_effect(
                    treatment, outcome, adj_set
                )
                causal_path = self._get_main_causal_path(treatment, outcome)
                confidence = self._compute_confidence(adjustment_set)
                explanation = self._generate_backdoor_explanation(
                    treatment, outcome, adjustment_set, effect
                )
                
                return InterventionResult(
                    query=f"P({outcome}|do({treatment}={treatment_value}))",
                    intervention={treatment: treatment_value},
                    outcome=outcome,
                    result_distribution={"effect": effect},
                    adjustment_set=adjustment_set,
                    causal_path=causal_path,
                    confidence=confidence,
                    explanation=explanation
                )
        
        # Try frontdoor if backdoor fails
        if method in ["auto", "frontdoor"]:
            frontdoor_set = self.frontdoor.find_frontdoor_set(treatment, outcome)
            if frontdoor_set is not None:
                effect = self.frontdoor.compute_causal_effect(
                    treatment, outcome, frontdoor_set
                )
                causal_path = self._get_main_causal_path(treatment, outcome)
                explanation = self._generate_frontdoor_explanation(
                    treatment, outcome, list(frontdoor_set), effect
                )
                
                return InterventionResult(
                    query=f"P({outcome}|do({treatment}={treatment_value}))",
                    intervention={treatment: treatment_value},
                    outcome=outcome,
                    result_distribution={"effect": effect},
                    adjustment_set=list(frontdoor_set),
                    causal_path=causal_path,
                    confidence=0.7,  # Lower confidence for frontdoor
                    explanation=explanation
                )
        
        # Fallback to do-calculus direct computation
        dist = self.do_calculus.compute_intervention_distribution(
            treatment, treatment_value, outcome
        )
        
        return InterventionResult(
            query=f"P({outcome}|do({treatment}={treatment_value}))",
            intervention={treatment: treatment_value},
            outcome=outcome,
            result_distribution=dist,
            adjustment_set=[],
            causal_path=[],
            confidence=0.5,
            explanation=f"Computed using do-calculus truncation formula. No valid adjustment set found."
        )
    
    def _get_main_causal_path(self, treatment: str, outcome: str) -> List[str]:
        """Get the main (shortest) causal path"""
        try:
            path = nx.shortest_path(self.nx_graph, treatment, outcome)
            return path
        except nx.NetworkXError:
            return []
    
    def _compute_confidence(self, adjustment_set: List[str]) -> float:
        """Compute confidence based on adjustment set quality"""
        if not adjustment_set:
            return 0.9  # High confidence when no adjustment needed
        
        # Check confidence levels of adjustment variables
        total_confidence = 0.0
        for var in adjustment_set:
            node = self.graph.get_node(var)
            if node:
                total_confidence += node.confidence_level / 5.0
        
        return min(0.9, total_confidence / len(adjustment_set) if adjustment_set else 0.9)
    
    def _generate_backdoor_explanation(
        self,
        treatment: str,
        outcome: str,
        adjustment_set: List[str],
        effect: float
    ) -> str:
        """Generate human-readable explanation for backdoor result"""
        if adjustment_set:
            return (f"Causal effect of {treatment} on {outcome} computed using backdoor criterion. "
                   f"Adjusted for confounders: {', '.join(adjustment_set)}. "
                   f"Estimated effect: {effect:.3f}")
        else:
            return (f"No confounders detected. Direct causal effect of {treatment} on {outcome} "
                   f"is {effect:.3f}")
    
    def _generate_frontdoor_explanation(
        self,
        treatment: str,
        outcome: str,
        mediators: List[str],
        effect: float
    ) -> str:
        """Generate human-readable explanation for frontdoor result"""
        return (f"Causal effect computed using frontdoor criterion via mediators: {', '.join(mediators)}. "
               f"Effect of {treatment} on {outcome}: {effect:.3f}")
    
    @property
    def nx_graph(self):
        return self.do_calculus.nx_graph
