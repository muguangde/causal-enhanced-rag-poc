#!/usr/bin/env python3
"""
Causal RAG PoC - Run Script
"""

import os
import sys
import argparse
import subprocess


def run_api():
    """Run FastAPI backend"""
    print("Starting FastAPI backend...")
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    subprocess.run([
        sys.executable, "-m", "uvicorn",
        "app.main:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ])


def run_frontend():
    """Run Streamlit frontend"""
    print("Starting Streamlit frontend...")
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        "frontend/streamlit_app.py",
        "--server.port", "8501",
        "--server.address", "0.0.0.0"
    ])


def run_demo():
    """Run demo script"""
    print("Running Causal RAG PoC Demo...")
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Add current directory to path
    sys.path.insert(0, os.getcwd())
    
    from app.models.causal_graph import (
        CausalGraph, CausalNode, CausalEdge, StructuralEquation,
        NodeType, EdgeType, ConfidenceLevel
    )
    from app.services.causal_builder import CausalKnowledgeBuilder
    from app.services.reasoning_engine import CausalReasoningEngine
    from app.services.counterfactual_learner import (
        CounterfactualLearner,
        ThermodynamicEvolver
    )
    
    print("\n" + "="*60)
    print("因果增强型RAG系统 PoC 演示")
    print("="*60)
    
    # Step 1: Build causal graph
    print("\n[Step 1] 构建因果图...")
    
    sample_docs = [
        "员工请假天数影响工作进度",
        "考勤记录影响审批结果",
        "部门人数影响工作分配",
        "请假类型决定薪资扣除比例"
    ]
    
    builder = CausalKnowledgeBuilder()
    
    # Create a sample graph manually for demo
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
                    "intercept": -1.0,
                    "coef_leave_days": 0.5,
                    "coef_attendance": 0.3
                }
            )
        ]
    )
    
    print(f"  - 节点数: {len(graph.nodes)}")
    print(f"  - 边数: {len(graph.edges)}")
    print(f"  - 图ID: {graph.id}")
    
    # Step 2: Create reasoning engine
    print("\n[Step 2] 创建因果推理引擎...")
    engine = CausalReasoningEngine(graph)
    print("  - do-演算器: 已初始化")
    print("  - 后门准则检测器: 已初始化")
    print("  - 前门准则检测器: 已初始化")
    
    # Step 3: Execute intervention query
    print("\n[Step 3] 执行干预查询...")
    print("  查询: P(approval_result | do(leave_days=3))")
    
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
    
    # Step 4: Counterfactual analysis
    print("\n[Step 4] 反事实分析...")
    learner = CounterfactualLearner(graph)
    
    cf_result = learner.reasoner.compute_counterfactual(
        evidence={"leave_days": 5, "attendance_record": "good"},
        counterfactual_vars={"leave_days": 2},
        outcome="approval_result"
    )
    
    print(f"  查询: {cf_result.query}")
    print(f"  反事实概率: {cf_result.probability:.2%}")
    print(f"  解释: {cf_result.explanation}")
    
    # Step 5: Thermodynamic evolution
    print("\n[Step 5] 热力学演化...")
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
    
    # Summary
    print("\n" + "="*60)
    print("演示完成!")
    print("="*60)
    print("\n核心功能验证:")
    print("  ✓ 因果图构建")
    print("  ✓ do-演算干预推理")
    print("  ✓ 反事实分析")
    print("  ✓ 热力学演化")
    print("\n启动完整系统:")
    print("  - API: python run.py api")
    print("  - 前端: python run.py frontend")


def main():
    parser = argparse.ArgumentParser(
        description="Causal RAG PoC Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "command",
        choices=["api", "frontend", "demo", "all"],
        help="Command to run: api (FastAPI), frontend (Streamlit), demo (CLI demo), all (both api and frontend)"
    )
    
    args = parser.parse_args()
    
    if args.command == "api":
        run_api()
    elif args.command == "frontend":
        run_frontend()
    elif args.command == "demo":
        run_demo()
    elif args.command == "all":
        import multiprocessing
        p1 = multiprocessing.Process(target=run_api)
        p2 = multiprocessing.Process(target=run_frontend)
        p1.start()
        p2.start()
        try:
            p1.join()
            p2.join()
        except KeyboardInterrupt:
            p1.terminate()
            p2.terminate()


if __name__ == "__main__":
    main()
