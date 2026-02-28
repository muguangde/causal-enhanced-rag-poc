"""
Causal RAG PoC - Counterfactual Learning Service
Implements the three-step counterfactual procedure and error-driven learning
"""

from typing import Dict, List, Optional, Any, Tuple
from loguru import logger
from datetime import datetime

from ..models.causal_graph import (
    CausalGraph, CausalNode, CausalEdge, StructuralEquation,
    CounterfactualResult, ConfidenceLevel
)


class CounterfactualReasoner:
    """
    Implements Pearl's three-step counterfactual procedure:
    1. Abduction: Update U given evidence
    2. Action: Modify model with intervention
    3. Prediction: Compute outcome in modified model
    """
    
    def __init__(self, causal_graph: CausalGraph):
        self.graph = causal_graph
    
    def compute_counterfactual(
        self,
        evidence: Dict[str, Any],
        counterfactual_vars: Dict[str, Any],
        outcome: str
    ) -> CounterfactualResult:
        """
        Compute counterfactual probability P(Y_x | e)
        
        Args:
            evidence: Observed facts (e.g., {"X": 1, "Y": 0})
            counterfactual_vars: What-if scenario (e.g., {"X": 0})
            outcome: Outcome variable to compute
        
        Returns:
            CounterfactualResult with probability and explanation
        """
        logger.info(f"Counterfactual query: P({outcome}_{{{counterfactual_vars}}} | {evidence})")
        
        # Step 1: Abduction - infer exogenous variables from evidence
        inferred_u = self._abduction(evidence)
        logger.debug(f"Abduction: inferred U = {inferred_u}")
        
        # Step 2: Action - create modified model
        modified_graph = self._action(counterfactual_vars)
        logger.debug(f"Action: modified graph edges = {len(modified_graph.edges)}")
        
        # Step 3: Prediction - compute outcome in modified model
        probability = self._prediction(modified_graph, inferred_u, outcome)
        logger.debug(f"Prediction: P({outcome}) = {probability}")
        
        # Generate explanation
        explanation = self._generate_explanation(
            evidence, counterfactual_vars, outcome, probability
        )
        
        return CounterfactualResult(
            query=f"P({outcome}_{counterfactual_vars} | {evidence})",
            evidence=evidence,
            counterfactual=counterfactual_vars,
            outcome=outcome,
            probability=probability,
            explanation=explanation
        )
    
    def _abduction(self, evidence: Dict[str, Any]) -> Dict[str, Any]:
        """
        Step 1: Abduction
        Infer exogenous variables U from observed evidence
        
        For linear models: u_i = x_i - f_i(pa_i)
        """
        inferred_u = {}
        
        for var, value in evidence.items():
            eq = self.graph.get_structural_equation(var)
            if eq:
                # Get parents' values from evidence or use defaults
                parents = self.graph.get_parents(var)
                parent_values = {}
                for p in parents:
                    if p in evidence:
                        parent_values[p] = evidence[p]
                    else:
                        # Use expected value (simplified)
                        parent_values[p] = 0.5
                
                # Compute residual (exogenous component)
                if eq.function_type == "linear":
                    predicted = sum(
                        eq.parameters.get(f"coef_{p}", 0) * parent_values.get(p, 0)
                        for p in parents
                    )
                    inferred_u[f"u_{var}"] = value - predicted
                else:
                    # For non-linear, use simplified approach
                    inferred_u[f"u_{var}"] = value * 0.1  # Placeholder
        
        return inferred_u
    
    def _action(self, counterfactual_vars: Dict[str, Any]) -> CausalGraph:
        """
        Step 2: Action
        Create modified graph with intervention
        
        Remove incoming edges to counterfactual variables and set their values
        """
        modified = self.graph.model_copy(deep=True)
        
        # Remove incoming edges to counterfactual variables
        new_edges = []
        for edge in modified.edges:
            if edge.target not in counterfactual_vars:
                new_edges.append(edge)
        modified.edges = new_edges
        
        return modified
    
    def _prediction(
        self,
        modified_graph: CausalGraph,
        inferred_u: Dict[str, Any],
        outcome: str
    ) -> float:
        """
        Step 3: Prediction
        Compute outcome probability in the modified model
        """
        # Get structural equation for outcome
        eq = modified_graph.get_structural_equation(outcome)
        if not eq:
            return 0.5  # Default if no equation
        
        # Compute value based on structural equation
        parents = modified_graph.get_parents(outcome)
        
        if eq.function_type == "linear":
            value = 0.0
            for p in parents:
                coef = eq.parameters.get(f"coef_{p}", 0.5)
                value += coef * 0.5  # Use expected parent value
            
            # Add exogenous component
            u_key = f"u_{outcome}"
            if u_key in inferred_u:
                value += inferred_u[u_key]
            
            # Convert to probability (sigmoid for binary outcome)
            import math
            probability = 1 / (1 + math.exp(-value))
            return probability
        
        elif eq.function_type == "logistic":
            value = eq.parameters.get("intercept", 0)
            for p in parents:
                coef = eq.parameters.get(f"coef_{p}", 0.5)
                value += coef * 0.5
            
            import math
            probability = 1 / (1 + math.exp(-value))
            return probability
        
        return 0.5  # Default
    
    def _generate_explanation(
        self,
        evidence: Dict[str, Any],
        counterfactual_vars: Dict[str, Any],
        outcome: str,
        probability: float
    ) -> str:
        """Generate human-readable explanation"""
        cf_str = ", ".join([f"{k}={v}" for k, v in counterfactual_vars.items()])
        ev_str = ", ".join([f"{k}={v}" for k, v in evidence.items()])
        
        return (f"Counterfactual analysis: Given observed {ev_str}, "
               f"if {cf_str}, the probability of {outcome} would be {probability:.2%}")


class CounterfactualLearner:
    """
    Error-driven learning using counterfactual analysis
    Identifies missing variables and optimizes causal graph
    """
    
    def __init__(self, causal_graph: CausalGraph):
        self.graph = causal_graph
        self.reasoner = CounterfactualReasoner(causal_graph)
        self.error_history: List[Dict] = []
    
    def analyze_error(
        self,
        task_context: Dict[str, Any],
        error_info: Dict[str, Any]
    ) -> CounterfactualResult:
        """
        Analyze task execution error using counterfactual reasoning
        
        Args:
            task_context: Context of the task (input, intermediate results)
            error_info: Information about the error (expected vs actual)
        
        Returns:
            CounterfactualResult with missing variables and suggestions
        """
        logger.info(f"Analyzing error: {error_info.get('type', 'unknown')}")
        
        # Extract relevant nodes from task context
        relevant_nodes = self._extract_relevant_nodes(task_context)
        
        # Build counterfactual queries
        counterfactual_queries = self._build_counterfactual_queries(
            relevant_nodes, error_info
        )
        
        # Execute counterfactual analysis
        best_result = None
        best_probability_diff = 0
        
        for query in counterfactual_queries:
            result = self.reasoner.compute_counterfactual(
                evidence=query["evidence"],
                counterfactual_vars=query["counterfactual"],
                outcome=error_info.get("outcome", "result")
            )
            
            # Check if this counterfactual explains the error
            expected_prob = error_info.get("expected_probability", 0.5)
            prob_diff = abs(result.probability - expected_prob)
            
            if prob_diff > best_probability_diff:
                best_probability_diff = prob_diff
                best_result = result
        
        # Identify missing variables
        if best_result:
            missing_vars = self._identify_missing_variables(
                best_result, error_info, relevant_nodes
            )
            best_result.missing_variables = missing_vars
            
            # Generate optimization suggestions
            suggestions = self._generate_suggestions(missing_vars)
            best_result.optimization_suggestions = suggestions
        
        # Record error for learning
        self.error_history.append({
            "timestamp": datetime.now(),
            "task_context": task_context,
            "error_info": error_info,
            "result": best_result
        })
        
        return best_result or CounterfactualResult(
            query="Error analysis failed",
            evidence=task_context,
            counterfactual={},
            outcome=error_info.get("outcome", "unknown"),
            probability=0.5,
            explanation="Unable to perform counterfactual analysis"
        )
    
    def _extract_relevant_nodes(self, context: Dict[str, Any]) -> List[str]:
        """Extract relevant causal nodes from task context"""
        relevant = []
        
        # Check which graph nodes appear in context
        for node in self.graph.nodes:
            if node.id in str(context) or node.name in str(context):
                relevant.append(node.id)
        
        # Also include nodes connected to the outcome
        if "outcome" in context:
            outcome = context["outcome"]
            parents = self.graph.get_parents(outcome)
            relevant.extend(parents)
        
        return list(set(relevant))
    
    def _build_counterfactual_queries(
        self,
        relevant_nodes: List[str],
        error_info: Dict[str, Any]
    ) -> List[Dict]:
        """Build counterfactual queries for analysis"""
        queries = []
        
        # Get actual values from error info
        actual_values = error_info.get("actual_values", {})
        expected_outcome = error_info.get("expected_outcome", {})
        
        # Generate counterfactual for each relevant node
        for node in relevant_nodes:
            if node in actual_values:
                # Try alternative values
                current_value = actual_values[node]
                alternatives = self._generate_alternatives(node, current_value)
                
                for alt_value in alternatives:
                    query = {
                        "evidence": actual_values.copy(),
                        "counterfactual": {node: alt_value}
                    }
                    queries.append(query)
        
        return queries
    
    def _generate_alternatives(self, node: str, current_value: Any) -> List[Any]:
        """Generate alternative values for counterfactual"""
        node_obj = self.graph.get_node(node)
        if not node_obj:
            return []
        
        alternatives = []
        
        if node_obj.type.value == "binary":
            # Flip binary value
            alternatives.append(not current_value if isinstance(current_value, bool) else 1 - current_value)
        elif node_obj.type.value == "categorical":
            # Try other categories
            for val in node_obj.domain:
                if val != current_value:
                    alternatives.append(val)
        else:
            # Continuous - try +/- 1 std dev
            if isinstance(current_value, (int, float)):
                alternatives.append(current_value + 1)
                alternatives.append(current_value - 1)
        
        return alternatives[:3]  # Limit alternatives
    
    def _identify_missing_variables(
        self,
        result: CounterfactualResult,
        error_info: Dict[str, Any],
        relevant_nodes: List[str]
    ) -> List[str]:
        """Identify potentially missing variables in the causal model"""
        missing = []
        
        # Check if counterfactual significantly changes probability
        expected_prob = error_info.get("expected_probability", 0.5)
        if abs(result.probability - expected_prob) > 0.3:
            # Large difference suggests missing variable
            for var in result.counterfactual.keys():
                if var not in relevant_nodes:
                    missing.append(var)
        
        # Check for unexplained variance
        if "unexplained_factors" in error_info:
            missing.extend(error_info["unexplained_factors"])
        
        return list(set(missing))
    
    def _generate_suggestions(self, missing_vars: List[str]) -> List[str]:
        """Generate optimization suggestions based on missing variables"""
        suggestions = []
        
        for var in missing_vars:
            suggestions.append(f"Consider adding '{var}' as a causal factor")
            suggestions.append(f"Collect data on '{var}' to estimate its effect")
        
        # General suggestions
        if missing_vars:
            suggestions.append("Review domain knowledge for additional confounders")
            suggestions.append("Consider expert consultation for causal structure validation")
        
        return suggestions
    
    def optimize_graph(self) -> CausalGraph:
        """
        Optimize causal graph based on accumulated error analysis
        """
        optimized = self.graph.model_copy(deep=True)
        
        # Analyze error patterns
        missing_var_counts: Dict[str, int] = {}
        for error_record in self.error_history:
            result = error_record.get("result")
            if result and hasattr(result, 'missing_variables'):
                for var in result.missing_variables:
                    missing_var_counts[var] = missing_var_counts.get(var, 0) + 1
        
        # Add frequently missing variables
        for var, count in missing_var_counts.items():
            if count >= 2:  # Threshold for adding
                logger.info(f"Adding frequently missing variable: {var}")
                # Add node
                new_node = CausalNode(
                    id=var,
                    name=var,
                    description=f"Added based on counterfactual learning",
                    confidence_level=ConfidenceLevel.CAUSAL_PENDING
                )
                optimized.nodes.append(new_node)
                
                # Add edges to outcomes where it was missing
                for error_record in self.error_history:
                    result = error_record.get("result")
                    if result and var in result.missing_variables:
                        outcome = result.outcome
                        new_edge = CausalEdge(
                            id=f"e_{var}_{outcome}",
                            source=var,
                            target=outcome,
                            description="Added by counterfactual learning"
                        )
                        optimized.edges.append(new_edge)
        
        return optimized


class ThermodynamicEvolver:
    """
    Implements thermodynamic evolution of the causal knowledge base
    Based on Gibbs free energy: G = H - TS
    """
    
    def __init__(self, causal_graph: CausalGraph):
        self.graph = causal_graph
        self.query_frequency: Dict[str, int] = {}
        self.temperature = 1.0
    
    def record_query(self, path: str):
        """Record a query on a causal path"""
        self.query_frequency[path] = self.query_frequency.get(path, 0) + 1
    
    def compute_free_energy(self) -> float:
        """
        Compute Gibbs free energy for the graph
        G = H - TS
        
        H (enthalpy): Model complexity (nodes + edges)
        S (entropy): Uncertainty in causal effects
        T (temperature): System activity level
        """
        H = self._compute_complexity()
        S = self._compute_entropy()
        T = self._compute_temperature()
        
        return H - T * S
    
    def _compute_complexity(self) -> float:
        """Compute model complexity (information cost)"""
        node_count = len(self.graph.nodes)
        edge_count = len(self.graph.edges)
        return node_count + edge_count
    
    def _compute_entropy(self) -> float:
        """Compute entropy (uncertainty in causal effects)"""
        total_entropy = 0.0
        
        for node in self.graph.nodes:
            # Higher confidence = lower entropy
            confidence = node.confidence_level.value / 5.0
            entropy = -confidence * (confidence + 0.01)  # Simplified entropy
            total_entropy += entropy
        
        return total_entropy
    
    def _compute_temperature(self) -> float:
        """Compute temperature (system activity)"""
        total_queries = sum(self.query_frequency.values())
        if total_queries == 0:
            return self.temperature
        
        # Normalize by graph size
        return self.temperature * (1 + total_queries / (len(self.graph.nodes) + 1))
    
    def evolve(self) -> CausalGraph:
        """
        Evolve the graph to minimize free energy
        - Strengthen frequently used paths
        - Decay unused paths
        """
        evolved = self.graph.model_copy(deep=True)
        
        # Update thermodynamic parameters for each node
        for node in evolved.nodes:
            node_queries = sum(
                count for path, count in self.query_frequency.items()
                if node.id in path
            )
            
            # Update energy based on usage
            if node_queries > 0:
                node.thermodynamic.energy_level = min(
                    1.0, 
                    node.thermodynamic.energy_level + 0.01 * node_queries
                )
                node.thermodynamic.entropy = max(
                    0.0,
                    node.thermodynamic.entropy - 0.005 * node_queries
                )
            else:
                # Decay unused nodes
                node.thermodynamic.energy_level = max(
                    0.1,
                    node.thermodynamic.energy_level - 0.001
                )
                node.thermodynamic.entropy = min(
                    1.0,
                    node.thermodynamic.entropy + 0.0005
                )
        
        # Update edge strengths based on usage
        for edge in evolved.edges:
            path_key = f"{edge.source}->{edge.target}"
            usage = self.query_frequency.get(path_key, 0)
            
            if usage > 0:
                edge.strength = min(1.0, edge.strength + 0.01 * usage)
            else:
                edge.strength = max(0.1, edge.strength - 0.005)
        
        return evolved
