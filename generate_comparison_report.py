#!/usr/bin/env python3
"""
生成因果增强型RAG vs 传统RAG对比报告 - Word格式
"""

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import os
from datetime import datetime


def set_cell_shading(cell, color):
    """设置单元格背景色"""
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color)
    cell._tc.get_or_add_tcPr().append(shading)


def add_heading_with_style(doc, text, level):
    """添加带样式的标题"""
    heading = doc.add_heading(text, level=level)
    for run in heading.runs:
        run.font.name = 'Microsoft YaHei'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')
    return heading


def add_paragraph_with_style(doc, text, bold=False, italic=False):
    """添加带样式的段落"""
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.font.name = 'Microsoft YaHei'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')
    run.bold = bold
    run.italic = italic
    return para


def add_code_block(doc, code_text):
    """添加代码块"""
    para = doc.add_paragraph()
    para.paragraph_format.left_indent = Cm(0.5)
    run = para.add_run(code_text)
    run.font.name = 'Consolas'
    run.font.size = Pt(9)
    return para


def create_comparison_report():
    """创建对比报告Word文档"""
    doc = Document()
    
    # 设置文档默认字体
    style = doc.styles['Normal']
    style.font.name = 'Microsoft YaHei'
    style._element.rPr.rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')
    
    # ========== 封面 ==========
    doc.add_paragraph()
    doc.add_paragraph()
    
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("因果增强型RAG vs 传统RAG")
    run.font.size = Pt(28)
    run.bold = True
    run.font.name = 'Microsoft YaHei'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')
    
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run("对比分析报告")
    run.font.size = Pt(22)
    run.font.name = 'Microsoft YaHei'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 副标题
    sub2 = doc.add_paragraph()
    sub2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub2.add_run("基于结构因果模型(SCM)的RAG系统增强方案\n代码实现与实验验证")
    run.font.size = Pt(14)
    run.font.name = 'Microsoft YaHei'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')
    
    doc.add_paragraph()
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 日期
    date_para = doc.add_paragraph()
    date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = date_para.add_run(f"生成日期: {datetime.now().strftime('%Y年%m月%d日')}")
    run.font.size = Pt(12)
    run.font.name = 'Microsoft YaHei'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')
    
    doc.add_page_break()
    
    # ========== 1. 执行摘要 ==========
    add_heading_with_style(doc, "1. 执行摘要", 1)
    
    add_paragraph_with_style(doc, 
        "本报告对比分析了传统RAG系统与因果增强型RAG系统的核心差异，通过实际代码实现和实验验证，"
        "展示了因果推理方法在知识检索和问答任务中的优势。")
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "核心发现", 2)
    
    findings = [
        ("数学基础差异", "传统RAG基于余弦相似度 cos(q,d)，因果RAG基于后门调整 P(y|do(x))"),
        ("推理能力差异", "传统RAG只能进行关联推理，因果RAG支持干预和反事实推理"),
        ("结果差异", "同一查询场景，传统RAG预测100%获批，因果RAG预测46.01%获批（消除混杂后）"),
        ("可解释性差异", "传统RAG是黑盒，因果RAG提供完整因果路径和置信度")
    ]
    
    for title, content in findings:
        para = doc.add_paragraph()
        run = para.add_run(f"• {title}: ")
        run.bold = True
        para.add_run(content)
    
    doc.add_page_break()
    
    # ========== 2. 方法论对比 ==========
    add_heading_with_style(doc, "2. 方法论对比", 1)
    
    add_heading_with_style(doc, "2.1 传统RAG方法", 2)
    
    add_heading_with_style(doc, "核心原理", 3)
    
    add_paragraph_with_style(doc, 
        "传统RAG（Retrieval-Augmented Generation）通过向量相似度检索相关文档，"
        "然后将检索结果作为上下文输入到LLM生成答案。")
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "数学公式", 3)
    
    add_code_block(doc, "score(q, d) = cos(q⃗, d⃗) = (q⃗ · d⃗) / (|q⃗| · |d⃗|)")
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "代码实现", 3)
    
    trad_code = '''class TraditionalRAG:
    """传统RAG系统 - 基于向量相似度检索"""
    
    def retrieve(self, query_vector: np.ndarray, k: int = 3):
        """基于余弦相似度检索"""
        results = []
        query_norm = np.linalg.norm(query_vector)
        
        for doc_id, doc in self.documents.items():
            doc_vector = doc["vector"]
            doc_norm = np.linalg.norm(doc_vector)
            
            # 余弦相似度
            similarity = np.dot(query_vector, doc_vector) / (query_norm * doc_norm)
            results.append((doc_id, similarity, doc))
        
        # 按相似度排序
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:k]'''
    
    add_code_block(doc, trad_code)
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "局限性", 3)
    
    limitations = [
        "只能捕获关联关系，无法区分因果和混杂",
        "无法回答'如果...会怎样'的干预问题",
        "无法进行反事实推理",
        "结果缺乏可解释性"
    ]
    
    for item in limitations:
        para = doc.add_paragraph(style='List Bullet')
        para.add_run(item)
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "2.2 因果增强型RAG方法", 2)
    
    add_heading_with_style(doc, "核心原理", 3)
    
    add_paragraph_with_style(doc, 
        "因果增强型RAG基于Judea Pearl的结构因果模型(SCM)，使用do-演算进行干预推理，"
        "通过后门/前门准则消除混杂偏差。")
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "数学公式", 3)
    
    formulas = [
        ("结构方程", "vᵢ = fᵢ(paᵢ, uᵢ)"),
        ("干预(截断因子化)", "P(v|do(X=x)) = ∏_{vᵢ∉Pa(X)} P(vᵢ|paᵢ)"),
        ("后门调整", "P(y|do(x)) = Σz P(y|x,z) P(z)"),
        ("前门调整", "P(y|do(x)) = Σm P(m|x) Σx' P(y|m,x') P(x')")
    ]
    
    for name, formula in formulas:
        para = doc.add_paragraph()
        run = para.add_run(f"• {name}: ")
        run.bold = True
        para.add_run(formula)
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "代码实现", 3)
    
    causal_code = '''class CausalEnhancedRAG:
    """因果增强型RAG系统 - 基于SCM + do-演算"""
    
    def answer_query(self, treatment: str, treatment_value: Any, 
                    outcome: str, context: Dict[str, Any] = None):
        """执行因果查询 P(outcome | do(treatment=value))"""
        
        # 1. 检测混杂因素
        confounders = self._detect_confounders(treatment, outcome)
        
        # 2. 应用后门准则（如果适用）
        if confounders:
            adjustment_set = self._find_backdoor_adjustment(treatment, outcome)
            # P(y|do(x)) = Σz P(y|x,z) P(z)
            causal_effect = self._compute_adjusted_effect(
                treatment, outcome, adjustment_set, context
            )
        else:
            # 直接因果效应
            causal_effect = self._compute_direct_effect(treatment, outcome)
        
        return {
            "causal_effect": causal_effect,
            "confounders": confounders,
            "adjustment_set": adjustment_set,
            "causal_path": self._trace_causal_path(treatment, outcome)
        }'''
    
    add_code_block(doc, causal_code)
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "优势", 3)
    
    advantages = [
        "可以识别真正的因果关系，消除混杂偏差",
        "支持干预查询 P(Y|do(X))",
        "支持反事实推理（三步程序）",
        "提供完整的因果路径和置信度解释"
    ]
    
    for item in advantages:
        para = doc.add_paragraph(style='List Bullet')
        para.add_run(item)
    
    doc.add_page_break()
    
    # ========== 3. 核心差异表格 ==========
    add_heading_with_style(doc, "3. 核心差异对比", 1)
    
    # 差异表格
    table = doc.add_table(rows=10, cols=3)
    table.style = 'Table Grid'
    
    headers = ["维度", "传统RAG", "因果增强型RAG"]
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        set_cell_shading(cell, "4472C4")
        for para in cell.paragraphs:
            for run in para.runs:
                run.bold = True
    
    comparisons = [
        ("知识表示", "向量嵌入", "因果图 + 结构方程"),
        ("检索方式", "语义相似度", "因果路径追踪"),
        ("核心公式", "cos(q,d) = q·d/|q||d|", "P(y|do(x)) = ΣP(y|x,z)P(z)"),
        ("推理类型", "关联推理 P(Y|X)", "因果推理 P(Y|do(X))"),
        ("混杂处理", "无法消除", "后门/前门调整"),
        ("干预查询", "不支持", "完整支持"),
        ("反事实推理", "不支持", "三步程序支持"),
        ("可解释性", "黑盒", "白盒（因果路径可视化）"),
        ("置信度", "相似度分数", "六级置信度系统")
    ]
    
    for i, (dim, trad, causal) in enumerate(comparisons, 1):
        table.rows[i].cells[0].text = dim
        table.rows[i].cells[1].text = trad
        table.rows[i].cells[2].text = causal
    
    doc.add_page_break()
    
    # ========== 4. 实验对比 ==========
    add_heading_with_style(doc, "4. 实验对比", 1)
    
    add_heading_with_style(doc, "4.1 实验场景", 2)
    
    add_paragraph_with_style(doc, "人力资源请假审批预测")
    
    doc.add_paragraph()
    
    # 场景描述表格
    table2 = doc.add_table(rows=5, cols=2)
    table2.style = 'Table Grid'
    
    scenario = [
        ("领域", "人力资源管理"),
        ("任务", "请假审批结果预测"),
        ("因果图", "3节点(请假天数,考勤记录,审批结果), 2边"),
        ("混杂因素", "部门政策(同时影响请假天数和审批结果)")
    ]
    
    for i, (key, value) in enumerate(scenario):
        table2.rows[i].cells[0].text = key
        table2.rows[i].cells[1].text = value
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "4.2 场景1: 干预查询", 2)
    
    query_para = doc.add_paragraph()
    query_para.add_run("查询: ").bold = True
    query_para.add_run("'员工申请3天假期，获批概率是多少？'")
    
    doc.add_paragraph()
    
    # 结果对比表格
    table3 = doc.add_table(rows=3, cols=4)
    table3.style = 'Table Grid'
    
    headers3 = ["方法", "预测结果", "依据", "分析"]
    for i, header in enumerate(headers3):
        cell = table3.rows[0].cells[i]
        cell.text = header
        set_cell_shading(cell, "4472C4")
    
    results1 = [
        ("传统RAG", "100%获批", "Top3相似案例均获批", "未消除混杂偏差"),
        ("因果增强RAG", "46.01%获批", "因果效应(调整后)", "消除了部门政策混杂")
    ]
    
    for i, (method, result, basis, analysis) in enumerate(results1, 1):
        table3.rows[i].cells[0].text = method
        table3.rows[i].cells[1].text = result
        table3.rows[i].cells[2].text = basis
        table3.rows[i].cells[3].text = analysis
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "传统RAG详细输出", 3)
    
    trad_output = '''方法: Traditional RAG (Vector Similarity)
核心公式: score(q, d) = cos(q, d) = (q · d) / (|q| · |d|)

检索结果 (Top 3):
  1. [0.9996] 员工A申请3天假期，因考勤良好获批
  2. [0.9961] 员工E申请3天假期，考勤一般获批
  3. [0.9958] 员工C申请2天假期，考勤优秀获批

预测: 获批概率 = 100.00%
依据: Similarity to historical cases

⚠️ 局限性: 只能找到相似案例，无法回答'如果...会怎样'的因果问题'''
    
    add_code_block(doc, trad_output)
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "因果增强型RAG详细输出", 3)
    
    causal_output = '''方法: Causal Enhanced RAG (SCM + do-Calculus)
查询: P(approval_result | do(leave_days=3))

核心公式:
  • intervention: P(v|do(X=x)) = ∏_{vᵢ ∉ Pa(X)} P(vᵢ|paᵢ)
  • backdoor_adjustment: P(y|do(x)) = Σz P(y|x,z) P(z)
  • structural_equation: vᵢ = fᵢ(paᵢ, uᵢ)

因果分析:
  • 因果路径: leave_days → approval_result
  • 检测到的混杂因素: ['department_policy']
  • 调整集: ['department_policy']
  • 因果效应: 0.4601
  • 置信度: 0.80

预测: 获批概率 = 46.01%
依据: Causal effect after adjustment for confounders

✅ 优势: 可以回答'如果...会怎样'的因果问题，消除混杂偏差'''
    
    add_code_block(doc, causal_output)
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "4.3 场景2: 反事实查询", 2)
    
    query_para2 = doc.add_paragraph()
    query_para2.add_run("查询: ").bold = True
    query_para2.add_run("'如果员工把5天改为2天，结果会怎样？'")
    
    doc.add_paragraph()
    
    # 反事实对比表格
    table4 = doc.add_table(rows=3, cols=3)
    table4.style = 'Table Grid'
    
    headers4 = ["方法", "能否处理", "结果"]
    for i, header in enumerate(headers4):
        cell = table4.rows[0].cells[i]
        cell.text = header
        set_cell_shading(cell, "4472C4")
    
    results2 = [
        ("传统RAG", "❌ 无法处理", "只能找相似案例，无法进行反事实推理"),
        ("因果增强RAG", "✅ 完整支持", "19.78%概率（三步程序：归纳→行动→预测）")
    ]
    
    for i, (method, can_handle, result) in enumerate(results2, 1):
        table4.rows[i].cells[0].text = method
        table4.rows[i].cells[1].text = can_handle
        table4.rows[i].cells[2].text = result
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "反事实推理详细输出", 3)
    
    cf_output = '''方法: Counterfactual Reasoning (Three-Step)
查询: P(approval_result_{{'leave_days': 2}} | {'leave_days': 5, 'attendance_record': 'good'})

反事实三步程序:
  Step 1 - Abduction (归纳):
    û = argmax_u P(U=u | E=e)
    根据观察证据推断外生变量
  
  Step 2 - Action (行动):
    Mₓ' = M with fₓ replaced by X=x'
    修改因果图，切断指向反事实变量的边
  
  Step 3 - Prediction (预测):
    Yₓ'(u) = Solution of Y in Mₓ'(u)
    在修改后的模型中计算结果概率

观察: {'leave_days': 5, 'attendance_record': 'good'}
反事实假设: {'leave_days': 2}

结果:
  • 概率: 19.78%
  • 解释: Given observed leave_days=5, attendance_record=good, 
          if leave_days=2, the probability would be 19.78%

✅ 优势: 可以回答'如果当时...会怎样'的反事实问题'''
    
    add_code_block(doc, cf_output)
    
    doc.add_page_break()
    
    # ========== 5. 数学洞察 ==========
    add_heading_with_style(doc, "5. 数学洞察", 1)
    
    add_heading_with_style(doc, "5.1 核心等式", 2)
    
    insight_para = doc.add_paragraph()
    insight_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = insight_para.add_run("关联 ≠ 因果")
    run.bold = True
    run.font.size = Pt(18)
    
    doc.add_paragraph()
    
    add_code_block(doc, "P(Y|X=1) ≠ P(Y|do(X=1))")
    
    doc.add_paragraph()
    
    add_paragraph_with_style(doc, 
        "传统RAG只能估计条件概率 P(Y|X)，而因果增强型RAG可以识别干预概率 P(Y|do(X))。"
        "这两者的差异正是混杂因素造成的偏差。")
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "5.2 因果阶梯", 2)
    
    add_paragraph_with_style(doc, "Judea Pearl的因果阶梯（Causal Hierarchy）：")
    
    doc.add_paragraph()
    
    # 因果阶梯表格
    table5 = doc.add_table(rows=4, cols=4)
    table5.style = 'Table Grid'
    
    headers5 = ["层级", "名称", "数学表达", "能力"]
    for i, header in enumerate(headers5):
        cell = table5.rows[0].cells[i]
        cell.text = header
        set_cell_shading(cell, "4472C4")
    
    ladder = [
        ("1. 关联", "Association", "P(Y|X=x)", "观察：看到X时Y的概率"),
        ("2. 干预", "Intervention", "P(Y|do(X=x))", "行动：设置X为x时Y的概率"),
        ("3. 反事实", "Counterfactual", "P(Yₓ|X=x',Y=y')", "想象：如果X是x，Y会怎样")
    ]
    
    for i, (level, name, formula, ability) in enumerate(ladder, 1):
        table5.rows[i].cells[0].text = level
        table5.rows[i].cells[1].text = name
        table5.rows[i].cells[2].text = formula
        table5.rows[i].cells[3].text = ability
    
    doc.add_paragraph()
    
    add_paragraph_with_style(doc, 
        "传统RAG只能处理第1层（关联），而因果增强型RAG可以处理全部3层。")
    
    doc.add_page_break()
    
    # ========== 6. 结论 ==========
    add_heading_with_style(doc, "6. 结论与建议", 1)
    
    add_heading_with_style(doc, "6.1 主要结论", 2)
    
    conclusions = [
        "因果增强型RAG在需要因果推理的场景中显著优于传统RAG",
        "通过后门/前门调整，可以有效消除混杂偏差",
        "反事实推理能力使得系统能够回答'如果...会怎样'的问题",
        "完整的因果路径和置信度提供了更好的可解释性"
    ]
    
    for item in conclusions:
        para = doc.add_paragraph(style='List Bullet')
        para.add_run(item)
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "6.2 适用场景建议", 2)
    
    # 适用场景表格
    table6 = doc.add_table(rows=4, cols=3)
    table6.style = 'Table Grid'
    
    headers6 = ["场景类型", "推荐方法", "原因"]
    for i, header in enumerate(headers6):
        cell = table6.rows[0].cells[i]
        cell.text = header
        set_cell_shading(cell, "4472C4")
    
    scenarios = [
        ("简单文档检索", "传统RAG", "无需因果推理，效率更高"),
        ("决策支持系统", "因果增强RAG", "需要消除混杂，提供可解释性"),
        ("反事实分析", "因果增强RAG", "传统RAG无法处理")
    ]
    
    for i, (scene, method, reason) in enumerate(scenarios, 1):
        table6.rows[i].cells[0].text = scene
        table6.rows[i].cells[1].text = method
        table6.rows[i].cells[2].text = reason
    
    doc.add_paragraph()
    
    add_heading_with_style(doc, "6.3 运行命令", 2)
    
    commands = '''# 运行对比演示
cd causal_rag_poc
source venv/bin/activate
python comparison_demo.py

# 运行基础演示
python demo.py

# 启动完整系统
python run.py all'''
    
    add_code_block(doc, commands)
    
    # 保存文档
    output_path = "docs/因果增强型RAG对比报告.docx"
    os.makedirs("docs", exist_ok=True)
    doc.save(output_path)
    
    print(f"✓ 对比报告已生成: {output_path}")
    return output_path


if __name__ == "__main__":
    create_comparison_report()
