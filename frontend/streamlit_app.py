"""
Causal RAG PoC - Streamlit Frontend
"""

import streamlit as st
import httpx
from typing import Dict, List, Optional
import json
import graphviz
import tempfile
import os

# API base URL
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def main():
    st.set_page_config(
        page_title="因果增强型RAG系统 PoC",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Sidebar
    st.sidebar.title("功能导航")
    page = st.sidebar.radio(
        ["因果图管理", "干预推理", "反事实分析", "知识库演化"],
        index=0
    )
    
    if page == "因果图管理":
        render_causal_graph_page()
    elif page == "干预推理":
        render_intervention_page()
    elif page == "反事实分析":
        render_counterfactual_page()
    elif page == "知识库演化":
        render_evolution_page()


def render_causal_graph_page():
    """Render causal graph management page"""
    st.header("📊 因果图管理")
    
    tab1, tab2 = st.tabs(["构建因果图", "查看因果图"])
    
    with tab1:
        st.subheader("从文档构建因果图")
        
        # Domain selection
        domain = st.select_slider(
            "选择领域",
            options=["hr", "finance", "medical", "general"],
            index=0
        )
        
        # Document input
        docs_input = st.text_area(
            "输入文档内容(每行一个文档)",
            height=300,
            value="员工请假天数影响工作进度\n考勤记录影响审批结果\n部门人数影响工作分配"
        )
        
        if st.button("构建因果图", type="primary"):
            with st.spinner("正在构建因果图..."):
                try:
                    response = httpx.post(
                        f"{API_BASE_URL}/api/v1/graph/build",
                        json={
                            "documents": docs_input.split("\n"),
                            "domain": domain
                        },
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.success(f"因果图构建成功! ID: {result['graph_id']}")
                        st.json(result)
                        
                        # Store graph ID in session
                        st.session_state["graph_id"] = result["graph_id"]
                    else:
                        st.error(f"构建失败: {response.text}")
                except Exception as e:
                    st.error(f"请求失败: {str(e)}")
    
    with tab2:
        st.subheader("查看当前因果图")
        
        graph_id = st.session_state.get("graph_id")
        if not graph_id:
            st.warning("请先构建因果图")
            return
        
        try:
            response = httpx.get(
                f"{API_BASE_URL}/api/v1/graph/{graph_id}",
                timeout=10.0
            )
            
            if response.status_code == 200:
                graph_data = response.json()
                
                # Display graph info
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("节点数", graph_data.get("node_count", 0))
                with col2:
                    st.metric("边数", graph_data.get("edge_count", 0))
                with col3:
                    st.metric("图ID", graph_id[:8])
                
                # Visualize graph
                st.subheader("因果图可视化")
                
                # Create graphviz visualization
                dot_data = graphviz.Digraph(comment='Causal Graph')
                dot_data.attr(rankdir='LR')
                
                # Add nodes
                for node in graph_data.get("nodes", []):
                    dot_data.node(node["id"], label=node["name"])
                
                # Add edges
                for edge in graph_data.get("edges", []):
                    dot_data.edge(edge["source"], edge["target"])
                
                # Render
                st.graphviz_chart(dot_data)
            else:
                st.error(f"获取因果图失败: {response.text}")
        except Exception as e:
            st.error(f"请求失败: {str(e)}")


def render_intervention_page():
    """Render intervention query page"""
    st.header("🔧 干预推理")
    
    st.markdown("""
    干预推理计算 P(Y|do(X=x)) - "如果...会怎样"的问题
    
    公式：$P(Y|do(X=x)) = \\\\sum_z P(Y|X=x,Z=z) P(Z=z)$
    """)
    
    col1, col2 = st.columns(5)
    
    with col1:
        st.subheader("查询参数")
        
        treatment = st.text_input("处理变量 (Treatment)", value="leave_days")
        treatment_value = st.number_input("处理值", value=3)
        outcome = st.text_input("结果变量 (Outcome)", value="approval_result")
        method = st.select_slider(
            "推理方法",
            options=["auto", "backdoor", "frontdoor"],
            index=0
        )
        
        if st.button("执行干预查询", type="primary"):
            with st.spinner("正在计算因果效应..."):
                try:
                    response = httpx.post(
                        f"{API_BASE_URL}/api/v1/query/intervention",
                        json={
                            "query_type": "intervention",
                            "treatment": treatment,
                            "treatment_value": treatment_value,
                            "outcome": outcome,
                            "method": method
                        },
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        
                        st.success("查询完成!")
                        
                        # Display results
                        st.subheader("查询结果")
                        
                        col1, col2 = st.columns(5)
                        with col1:
                            st.metric("置信度", f"{result.get('confidence', 0):.2f}")
                            st.metric("因果路径", " -> ".join(result.get('causal_path', [])))
                        with col2:
                            st.write("调整集:", result.get('adjustment_set', []))
                        
                        st.subheader("结果分布")
                        st.json(result.get('result', {}))
                        
                        st.subheader("解释")
                        st.info(result.get('explanation', ''))
                    else:
                        st.error(f"查询失败: {response.text}")
                except Exception as e:
                    st.error(f"请求失败: {str(e)}")
    
    with col2:
        st.subheader("理论说明")
        
        st.markdown("""
        ### do-演算三规则
        
        1. **删除规则**: 如果干预出现在X的方程中，删除该方程
        2. **截断乘积**: P(v|do(x)) = \\\\prod_{i: V_i \\\\notin X} P(v_i|pa_i)
        
        ### 后门准则
        
        满足以下条件的变量集Z可以用于调整
        1. Z阻断X和Y之间的所有后门路径
        2. Z不包含X的任何后代
        
        ### 前门准则
        
        当后门准则无法满足时,可以通过中介变量识别因果效应
        """)


def render_counterfactual_page():
    """Render counterfactual analysis page"""
    st.header("🔮 反事实分析")
    
    st.markdown("""
    反事实分析回答 "如果当初...会怎样"的问题
    
    公式: $P(Y_x | e)$ - 在观测证据e下,如果X变为x，Y的概率
    """)
    
    tab1, tab2 = st.tabs(["反事实查询", "错误分析"])
    
    with tab1:
        st.subheader("反事实查询")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.text_input("结果变量", value="approval_result")
        with col2:
            st.text_area("观测证据 (JSON)", value='{"leave_days": 3, "attendance_record": "good"}', height=100)
        with col3:
            st.text_area("反事实情景 (JSON)", value='{"leave_days": 1}', height=100)
        
        if st.button("执行反事实查询", type="primary"):
            with st.spinner("正在计算反事实概率..."):
                try:
                    evidence = json.loads(st.session_state.get("evidence", "{}"))
                    counterfactual = json.loads(st.session_state.get("counterfactual", "{}"))
                    outcome = st.session_state.get("outcome", "approval_result")
                    
                    response = httpx.post(
                        f"{API_BASE_URL}/api/v1/query/counterfactual",
                        json={
                            "evidence": evidence,
                            "counterfactual": counterfactual,
                            "outcome": outcome
                        },
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.success("查询完成!")
                        st.json(result)
                    else:
                        st.error(f"查询失败: {response.text}")
                except Exception as e:
                    st.error(f"请求失败: {str(e)}")
    
    with tab2:
        st.subheader("错误分析")
        
        st.markdown("通过反事实分析识别错误原因和遗漏变量")
        
        col1, col2 = st.columns(5)
        
        with col1:
            st.text_area("任务上下文 (JSON)", value='{"task": "leave_approval", "input": {"leave_days": 5}}', height=150)
        with col2:
            st.text_area("错误信息 (JSON)", value='{"expected": "approved", "actual": "rejected", "outcome": "approval_result"}', height=150)
        
        if st.button("分析错误", type="primary"):
            with st.spinner("正在分析错误..."):
                try:
                    response = httpx.post(
                        f"{API_BASE_URL}/api/v1/error/analyze",
                        json={
                            "task_context": json.loads(st.session_state.get("task_context", "{}")),
                            "error_info": json.loads(st.session_state.get("error_info", "{}"))
                        },
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.success("分析完成!")
                        
                        st.subheader("分析结果")
                        st.write(f"**遗漏变量**: {result.get('missing_variables', [])}")
                        prob_val = result.get('probability', 0.5)
                        st.write(f"**概率**: {prob_val:.2%}")
                        
                        st.subheader("优化建议")
                        for suggestion in result.get('suggestions', []):
                            st.write(f"- {suggestion}")
                    else:
                        st.error(f"分析失败: {response.text}")
                except Exception as e:
                    st.error(f"请求失败: {str(e)}")


def render_evolution_page():
    """Render knowledge base evolution page"""
    st.header("🔄 知识库演化")
    
    st.markdown("""
    基于信息热力学的知识库演化机制
    
    **吉布斯自由能**: G = H - TS
    - H (信息成本): 模型复杂度
    - S (信息熵): 因果效应不确定性
    - T (系统活跃度): 查询频率
    """)
    
    graph_id = st.session_state.get("graph_id")
    if not graph_id:
        st.warning("请先构建因果图")
        return
    
    col1, col2 = st.columns(5)
    
    with col1:
        st.subheader("演化控制")
        
        if st.button("执行演化", type="primary"):
            with st.spinner("正在演化知识库..."):
                try:
                    response = httpx.post(
                        f"{API_BASE_URL}/api/v1/graph/{graph_id}/evolve",
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.success("演化完成!")
                        
                        # Display energy change
                        st.metric("旧自由能", f"{result.get('old_free_energy', 0):.4f}")
                        st.metric("新自由能", f"{result.get('new_free_energy', 0):.4f}")
                        st.metric("能量变化", f"{result.get('energy_change', 0):.4f}")
                        
                        if result.get('energy_change', 0) < 0:
                            st.success("系统能量降低，更加稳定!")
                        else:
                            st.warning("系统能量升高，可能需要更多演化")
                    else:
                        st.error(f"演化失败: {response.text}")
                except Exception as e:
                    st.error(f"请求失败: {str(e)}")
    
    with col2:
        st.subheader("演化原理")
        
        st.markdown("""
        ### 热力学演化规则
        
        1. **能量最小化**: 系统趋向于吉布斯自由能最小的状态
        2. **路径强化**: 频繁查询的因果路径形成低能沟槽
        3. **知识衰减**: 不活跃的知识逐渐被遗忘
        4. **神经可塑性**: 使用频率驱动连接强度变化
        
        ### 演化效果
        
        - 高频路径: 检索优先级提升，参数更精细
        - 低频路径: 逐渐衰减，可能被剪枝
        - 反事实学习: 错误追溯驱动结构调整
        """)


if __name__ == "__main__":
    main()
