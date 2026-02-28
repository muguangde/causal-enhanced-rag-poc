"""
Causal RAG PoC - Sample Data for HR Domain
"""

from typing import List, Dict, Any
from pydantic import BaseModel


# Sample HR documents for testing
SAMPLE_HR_DOCUMENTS = [
    {
        "title": "员工请假管理制度",
        "content": """
员工请假管理制度

一、请假类型
1. 事假：因私事请假，天数限制：每年累计不超过5天
2. 病假：因病请假，需提供医院证明，天数限制：根据工龄计算
3. 年假：带薪年假
工龄满1年可享受5天年假

二、请假审批流程
1. 员工提交请假申请，注明请假类型和天数
2. 直属主管初审
3. 部门经理复审
4. 人事部门备案

三、薪资扣除规则
请假天数影响当月薪资
事假超过3天，扣除当月绩效奖金的20%
病假期间不扣除基本工资

四、考勤记录影响
请假期间考勤记录标记为"请假"
连续请假超过3天需部门经理特批

五、工作交接
请假前需完成工作交接
确保业务连续性
"""
    },
    {
        "title": "考勤管理制度",
        "content": """
考勤管理制度

一、 考勤方式
1. 指纹打卡
2. 人脸识别
3. 手机APP打卡

二、 考勤时间
标准工作时间: 9:00-18:00
弹性工作时间: 需提前申请

三、 迟到处理
迟到15分钟以内: 不扣款
迟到15-30分钟: 扣款50元
迟到30分钟以上: 扣款100元并警告

月累计迟到3次: 严重警告

四、 考勤记录用途
1. 计算薪资
2. 评估绩效
3. 审批请假
"""
    },
    {
        "title": "薪酬管理制度",
        "content": """
薪酬管理制度

一、 薪资构成
1. 基本工资
2. 绩效奖金
3. 年终奖
4. 各类补贴

二、 绩效考核
每季度进行绩效评估
绩效等级: A/B/C/D

三、 薪资调整
每年1月进行薪资调整
调整依据:
1. 绩效考核结果
2. 市场薪酬水平
3. 公司经营状况

四、 审批权限
薪酬调整需HR总监审批
"""
    },
    {
        "title": "审批权限制度",
        "content": """
审批权限制度

一、 审批层级
1. 普通审批: 直属主管
2. 中级审批: 部门经理
3. 高级审批: 总监/VP

4. 特殊审批: CEO

二、 审批金额权限
1. 1000元以下: 直属主管
2. 1000-5000元: 部门经理
3. 5000-10000元: 总监
4. 10000元以上: CEO

三、 审批时限
普通审批: 1个工作日
中级审批: 2个工作日
高级审批: 3个工作日
特殊审批: 5个工作日
"""
    }
]


class SampleCausalGraph:
    """Sample causal graph for HR domain"""
    
    @staticmethod
    def create_hr_causal_graph():
        """Create a sample HR causal graph"""
        from ..models.causal_graph import (
            CausalGraph, CausalNode, CausalEdge, StructuralEquation,
            NodeType, EdgeType, ConfidenceLevel
        )
        
        graph = CausalGraph(
            id="cg_hr_sample",
            name="人力资源因果图",
            version="1.0.0"
        )
        
        # Add nodes
        nodes = [
            CausalNode(
                id="leave_days",
                name="请假天数",
                type=NodeType.CONTINUOUS,
                domain=[0, 30],
                description="员工申请的请假天数",
                confidence_level=ConfidenceLevel.VERIFIED_CORRECT
            ),
            CausalNode(
                id="leave_type",
                name="请假类型",
                type=NodeType.CATEGORICAL,
                domain=["事假", "病假", "年假"],
                description="请假的类型",
                confidence_level=ConfidenceLevel.AVERIFIED_CORRECT
            ),
            CausalNode(
                id="attendance_record",
                name="考勤记录",
                type=NodeType.CATEGORICAL,
                domain=["excellent", "good", "average", "poor"],
                description="员工的考勤记录状态",
                confidence_level=ConfidenceLevel.AABSOLUTE_CORRECT
            ),
            CausalNode(
                id="dept_staff_count",
                name="部门在岗人数",
                type=NodeType.CONTINUOUS,
                domain=[1, 100],
                description="部门当前在岗员工数",
                confidence_level=ConfidenceLevel.VERIFIED_CORRECT
            ),
            CausalNode(
                id="work_impact",
                name="工作影响",
                type=NodeType.CCONTINUOUS,
                domain=[0, 10],
                description="请假对工作的影响程度",
                confidence_level=ConfidenceLevel.PENDING
            ),
            CausalNode(
                id="approval_result",
                name="审批结果",
                type=NodeType.BINARY,
                domain=["approved", "rejected"],
                description="请假审批的最终结果",
                confidence_level=ConfidenceLevel.VERIFIED_CORRECT
            ),
            CausalNode(
                id="salary_deduction",
                name="薪资扣除",
                type=NodeType.CONTINUOUS,
                domain=[0, 5000],
                description="因请假扣除的薪资金额",
                confidence_level=ConfidenceLevel.VERIFIED_CORRECT
            ),
        ]
        graph.nodes = nodes
        
        # Add edges
        edges = [
            CausalEdge(
                id="e1",
                source="leave_days",
                target="work_impact",
                type=EdgeType.DIRECTED,
                strength=0.8,
                description="请假天数影响工作影响"
            ),
            CausalEdge(
                id="e2",
                source="leave_type",
                target="salary_deduction",
                type=EdgeType.DIRECTED,
                strength=0.9,
                description="请假类型决定薪资扣除"
            ),
            CausalEdge(
                id="e3",
                source="attendance_record",
                target="approval_result",
                type=EdgeType.DIRECTED,
                strength=0.6,
                description="考勤记录影响审批结果"
            ),
            CausalEdge(
                id="e4",
                source="work_impact",
                target="approval_result",
                type=EdgeType.DIRECTED,
                strength=0.7,
                description="工作影响影响审批结果"
            ),
            CausalEdge(
                id="e5",
                source="dept_staff_count",
                target="work_impact",
                type=EdgeType.DIRECTED,
                strength=0.5,
                description="部门人数影响工作影响"
            ),
            CausalEdge(
                id="e6",
                source="leave_days",
                target="salary_deduction",
                type=EdgeType.DIRECTED,
                strength=0.7,
                description="请假天数直接影响薪资扣除"
            ),
        ]
        graph.edges = edges
        
        # Add structural equations
        equations = [
            StructuralEquation(
                node="work_impact",
                equation="work_impact = 0.3 * leave_days - 0.2 * dept_staff_count + u1",
                function_type="linear",
                parameters={
                    "coef_leave_days": 0.3,
                    "coef_dept_staff_count": -0.2,
                    "noise_variance": 0.1
                }
            ),
            StructuralEquation(
                node="approval_result",
                equation="approval = sigmoid(0.5 * work_impact + 0.3 * attendance_record)",
                function_type="logistic",
                parameters={
                    "intercept": -1.0,
                    "coef_work_impact": 1.5,
                    "coef_attendance_record": 0.8
                }
            ),
            StructuralEquation(
                node="salary_deduction",
                equation="deduction = 100 * leave_type_factor + 50 * leave_days",
                function_type="linear",
                parameters={
                    "coef_leave_type": 100,
                    "coef_leave_days": 50,
                    "base_deduction": 0
                }
            ),
        ]
        graph.structural_equations = equations
        
        return graph


# Export
SAMPLE_DOCUMENTS = [doc["content"] for doc in SAMPLE_HR_DOCUMENTS]
SAMPLE_CAUSAL_GRAPH = create_hr_causal_graph()
