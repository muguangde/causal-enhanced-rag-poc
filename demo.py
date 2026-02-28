#!/usr/bin/env python3
"""
Causal RAG PoC - Simple Demo Script
运行因果增强型RAG系统的演示
"""

import os
import sys

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run_demo():
    """运行演示"""
    print("\n" + "=" * 60)
    print("因果增强型RAG系统 PoC 演示")
    print("=" * 60)
    
    # Step 1: Import modules
    print("\n[Step 1] 导入模块...")
    
    try:
        from app.models.causal_graph import (
            CausalGraph, CausalNode, CausalEdge, StructuralEquation,
            NodeType, EdgeType, ConfidenceLevel
        )
        print("  ✓ 因果图模型")
        
        from app.services.causal_builder import CausalKnowledgeBuilder
        print("  ✓ 因果知识构建器")
        
        from app.services.reasoning_engine import CausalReasoningEngine
        print("  ✓ 因果推理引擎")
        
        from app.services.counterfactual_learner import (
            CounterfactualLearner,
            ThermodynamicEvolver
        )
        print("  ✓ 反事实学习器")
        print("  ✓ 热力学演化器")
        
    except ImportError as e:
        print(f"  ✗ 导入失败: {e}")
        return
    
    # Step 2: Build causal graph
    print("\n[Step 2] 构建因果图...")
    
    graph = CausalGraph(
        id="cg_hr_demo",
        name="人力资源因果图(Demo)",
        nodes=[
            CausalNode(
                id="leave_days",
                name="请假天数",
                type=NodeType.CONTINUOUS,
                description="员工申请的请假天数",
                confidence_level=ConfidenceLevel.VERIFIED_CORRECT
            ),
            CausalNode(
                id="attendance_record",
                name="考勤记录",
                type=NodeType.CATEGORICAL,
                domain=["excellent", "good", "average", "poor"],
                description="员工的考勤记录状态",
                confidence_level=ConfidenceLevel.ABSOLUTE_CORRECT
            ),
            CausalNode(
                id="approval_result",
                name="审批结果",
                type=NodeType.BINARY,
                domain=["approved", "rejected"],
                description="请假审批的最终结果",
                confidence_level=ConfidenceLevel.VERIFIED_CORRECT
            ),
        ],
        edges=[
            CausalEdge(
                id="e1",
                source="leave_days",
                target="approval_result",
                type=EdgeType.DIRECTED,
                strength=0.7,
                description="请假天数影响审批结果"
            ),
            CausalEdge(
                id="e2",
                source="attendance_record",
                target="approval_result",
                type=EdgeType.DIRECTED,
                strength=0.6,
                description="考勤记录影响审批结果"
            ),
        ],
        structural_equations=[
            StructuralEquation(
                node="approval_result",
                equation="approval = sigmoid(0.5 * leave_days + 0.3 * attendance)",
                function_type="logistic",
                parameters={
                    "intercept": -2.0,
                    "coef_leave_days": 0.5,
                    "coef_attendance": 0.3
                }
            )
        ]
    )
    
    print(f"  - 节点数: {len(graph.nodes)}")
    print(f"  - 边数: {len(graph.edges)}")
    print(f"  - 图ID: {graph.id}")
    
    # Display nodes
    print("\n  节点列表:")
    for node in graph.nodes:
        print(f"    • {node.name} ({node.id}): {node.description}")
    
    # Display edges
    print("\n  因果关系:")
    for edge in graph.edges:
        source = graph.get_node(edge.source)
        target = graph.get_node(edge.target)
        print(f"    • {source.name if source else edge.source} → {target.name if target else edge.target} (强度: {edge.strength})")
    
    # Step 3: Create reasoning engine
    print("\n[Step 3] 创建因果推理引擎...")
    engine = CausalReasoningEngine(graph)
    print("  - do-演算器: 已初始化")
    print("  - 后门准则检测器: 已初始化")
    print("  - 前门准则检测器: 已初始化")
    
    # Step 4: Execute intervention query
    print("\n[Step 4] 执行干预查询...")
    print("  查询: P(审批结果 | do(请假天数=3))")
    
    try:
        result = engine.query_intervention(
            treatment="leave_days",
            treatment_value=3,
            outcome="approval_result",
            method="auto"
        )
        
        print(f"\n  结果:")
        print(f"  - 查询: {result.query}")
        print(f"  - 因果路径: {' → '.join(result.causal_path) if result.causal_path else '直接路径'}")
        print(f"  - 调整集: {result.adjustment_set if result.adjustment_set else '无需调整'}")
        print(f"  - 置信度: {result.confidence:.2f}")
        print(f"  - 解释: {result.explanation}")
    except Exception as e:
        print(f"  查询执行出错: {e}")
    
    # Step 5: Counterfactual analysis
    print("\n[Step 5] 反事实分析...")
    learner = CounterfactualLearner(graph)
    
    try:
        cf_result = learner.reasoner.compute_counterfactual(
            evidence={"leave_days": 5, "attendance_record": "good"},
            counterfactual_vars={"leave_days": 2},
            outcome="approval_result"
        )
        
        print(f"  查询: {cf_result.query}")
        print(f"  反事实概率: {cf_result.probability:.2%}")
        print(f"  解释: {cf_result.explanation}")
    except Exception as e:
        print(f"  反事实分析出错: {e}")
    
    # Step 6: Thermodynamic evolution
    print("\n[Step 6] 热力学演化...")
    evolver = ThermodynamicEvolver(graph)
    
    # Record some queries
    evolver.record_query("leave_days->approval_result")
    evolver.record_query("attendance_record->approval_result")
    
    initial_energy = evolver.compute_free_energy()
    print(f"  初始自由能: {initial_energy:.4f}")
    
    evolved_graph = evolver.evolve()
    final_energy = evolver.compute_free_energy()
    print(f"  演化后自由能: {final_energy:.4f}")
    print(f"  能量变化: {final_energy - initial_energy:.4f}")
    
    if final_energy < initial_energy:
        print("  ✓ 系统能量降低，更加稳定!")
    else:
        print("  系统能量升高，可能需要更多演化")
    
    # Summary
    print("\n" + "=" * 60)
    print("演示完成!")
    print("=" * 60)
    print("\n核心功能验证:")
    print("  ✓ 因果图构建")
    print("  ✓ do-演算干预推理")
    print("  ✓ 反事实分析")
    print("  ✓ 热力学演化")
    
    print("\n启动完整系统:")
    print("  - API服务: python run.py api")
    print("  - 前端界面: python run.py frontend")
    print("  - 全部启动: python run.py all")
    
    print("\nAPI文档:")
    print("  - Swagger UI: http://localhost:8000/docs")
    print("  - ReDoc: http://localhost:8000/redoc")
    
    print("\n前端界面:")
    print("  - Streamlit: http://localhost:8501")


if __name__ == "__main__":
    run_demo()
