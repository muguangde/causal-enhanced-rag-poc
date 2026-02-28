# 因果增强型RAG系统 PoC

基于结构因果模型(SCM)与类脑知识库的增强型RAG系统概念验证项目。

## 项目结构

```
causal_rag_poc/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI入口
│   ├── config.py            # 配置管理
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py        # API路由
│   │   └── schemas.py       # 数据模型
│   ├── models/
│   │   ├── __init__.py
│   │   ├── causal_graph.py  # 因果图模型
│   │   └── knowledge_unit.py # 知识单元模型
│   └── services/
│       ├── __init__.py
│       ├── causal_builder.py     # 因果知识构建器
│       ├── reasoning_engine.py   # 因果推理引擎
│       └── counterfactual_learner.py # 反事实学习器
├── frontend/
│   └── streamlit_app.py     # Streamlit前端
├── data/
│   └── sample_data.py       # 示例数据
├── requirements.txt
├── run.py                   # 运行脚本
├── .env.example             # 环境变量示例
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
cd causal_rag_poc
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑.env文件，填入你的API密钥
```

### 3. 运行演示

```bash
python run.py demo
```

### 4. 启动完整系统

```bash
# 启动API服务
python run.py api

# 新终端启动前端
python run.py frontend

# 或同时启动
python run.py all
```

## 核心功能

### 1. 因果图构建

从非结构化文档中自动提取因果结构：

```python
from app.services.causal_builder import CausalKnowledgeBuilder

builder = CausalKnowledgeBuilder()
graph = await builder.build_from_documents(
    documents=["员工请假天数影响工作进度", "考勤记录影响审批结果"],
    domain="hr"
)
```

### 2. 干预推理

执行 do-演算查询：

```python
from app.services.reasoning_engine import CausalReasoningEngine

engine = CausalReasoningEngine(graph)
result = engine.query_intervention(
    treatment="leave_days",
    treatment_value=3,
    outcome="approval_result"
)
```

### 3. 反事实分析

回答"如果当初...会怎样"的问题：

```python
from app.services.counterfactual_learner import CounterfactualReasoner

reasoner = CounterfactualReasoner(graph)
result = reasoner.compute_counterfactual(
    evidence={"leave_days": 5, "attendance_record": "good"},
    counterfactual_vars={"leave_days": 2},
    outcome="approval_result"
)
```

### 4. 热力学演化

基于吉布斯自由能的知识库演化：

```python
from app.services.counterfactual_learner import ThermodynamicEvolver

evolver = ThermodynamicEvolver(graph)
evolver.record_query("leave_days->approval_result")
evolved_graph = evolver.evolve()
```

## API端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/api/v1/graph/build` | POST | 从文档构建因果图 |
| `/api/v1/graph/{id}` | GET | 获取因果图详情 |
| `/api/v1/query/intervention` | POST | 执行干预查询 |
| `/api/v1/query/counterfactual` | POST | 执行反事实查询 |
| `/api/v1/error/analyze` | POST | 错误分析 |
| `/api/v1/graph/{id}/evolve` | POST | 演化知识库 |

## 技术栈

- **后端**: FastAPI, Python 3.10+
- **前端**: Streamlit
- **因果推理**: DoWhy, CausalNex, NetworkX
- **向量存储**: FAISS / Milvus
- **图数据库**: Neo4j (可选)
- **LLM**: OpenAI GPT-4 / 智谱GLM

## 核心公式

### 结构因果模型
$$x_i = f_i(pa_i, u_i)$$

### 干预分布(截断乘积)
$$P(v|do(x)) = \prod_{i: V_i \notin X} P(v_i|pa_i)$$

### 后门准则调整
$$P(y|do(x)) = \sum_z P(y|x,z) P(z)$$

### 吉布斯自由能
$$G = H - TS$$

## 许可证

MIT License
