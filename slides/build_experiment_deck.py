from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "slides" / "proof-ir-pcr-experiments.pptx"

WHITE = RGBColor(255, 255, 255)
INK = RGBColor(38, 45, 54)
MUTED = RGBColor(102, 112, 123)
BLUE = RGBColor(41, 104, 181)
LIGHT_BLUE = RGBColor(232, 241, 251)
PALE = RGBColor(247, 249, 252)
GREEN = RGBColor(46, 133, 85)
RED = RGBColor(184, 65, 65)
LINE = RGBColor(214, 221, 230)


prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def add_box(slide, x, y, w, h, fill=WHITE, line=LINE, radius=True):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line
    shape.line.width = Pt(0.8)
    return shape


def add_text(slide, text, x, y, w, h, size=16, color=INK, bold=False,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.04)
    frame.margin_right = Inches(0.04)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    frame.vertical_anchor = valign
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = text
    run.font.name = "Aptos"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_bullets(slide, items, x, y, w, h, size=16, color=INK, gap=5):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.04)
    frame.margin_right = Inches(0.04)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.space_after = Pt(gap)
        paragraph.level = 0
        run = paragraph.add_run()
        run.text = "• " + item
        run.font.name = "Aptos"
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return box


def add_header(slide, title, subtitle=None, section=None):
    add_text(slide, title, 0.7, 0.42, 11.9, 0.48, 25, INK, True)
    if subtitle:
        add_text(slide, subtitle, 0.72, 0.97, 11.7, 0.32, 12, MUTED)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(1.43), Inches(11.9), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = LINE
    line.line.fill.background()
    if section:
        add_text(slide, section.upper(), 11.2, 0.48, 1.35, 0.3, 9, BLUE, True, PP_ALIGN.RIGHT)


def add_footer(slide, text="Proof-Carrying Reduction"):
    add_text(slide, text, 0.72, 7.08, 5.5, 0.2, 9, MUTED)


def add_arrow(slide, x, y, w=0.35, h=0.18, color=MUTED):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def add_card(slide, title, body, x, y, w, h, accent=BLUE):
    card = add_box(slide, x, y, w, h, WHITE, LINE)
    band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.07), Inches(h))
    band.fill.solid()
    band.fill.fore_color.rgb = accent
    band.line.fill.background()
    add_text(slide, title, x + 0.22, y + 0.18, w - 0.35, 0.35, 15, INK, True)
    add_text(slide, body, x + 0.22, y + 0.66, w - 0.38, h - 0.8, 12, MUTED)
    return card


def add_label_box(slide, text, x, y, w, h, fill=LIGHT_BLUE, color=BLUE, size=12):
    box = add_box(slide, x, y, w, h, fill, fill)
    add_text(slide, text, x + 0.05, y + 0.04, w - 0.1, h - 0.08, size, color, True,
             PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    return box


def add_bar(slide, label, value, max_value, x, y, label_w=2.7, bar_w=5.1):
    add_text(slide, label, x, y - 0.02, label_w, 0.25, 11, INK)
    outline = add_box(slide, x + label_w + 0.1, y, bar_w, 0.22, PALE, PALE, False)
    fill = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + label_w + 0.1), Inches(y), Inches(bar_w * value / max_value), Inches(0.22))
    fill.fill.solid()
    fill.fill.fore_color.rgb = BLUE if value < 0.1 else RGBColor(31, 83, 146)
    fill.line.fill.background()
    add_text(slide, f"{value:.2f}s", x + label_w + bar_w + 0.25, y - 0.02, 0.6, 0.25, 11, MUTED)


def new_slide(title, subtitle=None, section=None):
    slide = prs.slides.add_slide(BLANK)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = WHITE
    add_header(slide, title, subtitle, section)
    add_footer(slide)
    return slide


# 1. Cover
slide = prs.slides.add_slide(BLANK)
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = WHITE
add_text(slide, "Proof-Carrying Reduction", 0.85, 1.25, 8.8, 0.65, 34, INK, True)
add_text(slide, "用于异构硬件验证证据组合的中间表示与核验内核", 0.88, 2.05, 8.8, 0.42, 19, MUTED)
add_text(slide, "实验汇报", 0.9, 3.05, 2.0, 0.35, 14, BLUE, True)
add_text(slide, "HWMCC24 benchmark · RTL pipeline · Lean 4", 0.9, 3.48, 5.5, 0.3, 12, MUTED)
add_text(slide, "核心问题", 0.9, 5.1, 1.2, 0.25, 11, BLUE, True)
add_text(slide, "如何严格判断来自不同模型、求解器和时间范围的局部证据，能够共同闭合原 RTL 的无界安全目标？", 0.9, 5.42, 6.2, 0.65, 17, INK)
# simple proof graph mark
for x, y, text, fill in [(9.0, 1.55, "RTL", BLUE), (10.7, 2.35, "AIGER", LIGHT_BLUE), (8.9, 3.55, "BMC", PALE), (10.9, 4.35, "PCR", BLUE), (9.0, 5.5, "Lean", LIGHT_BLUE)]:
    add_label_box(slide, text, x, y, 1.25, 0.55, fill, WHITE if fill == BLUE else BLUE, 12)
add_arrow(slide, 10.25, 1.78, 0.34, 0.16)
add_arrow(slide, 10.0, 3.0, 0.34, 0.16)
add_arrow(slide, 10.25, 4.7, 0.34, 0.16)
add_footer(slide, "Proof-Carrying Reduction · experiment report")

# 2. Problem
slide = new_slide("为什么普通任务树不够", "验证证据的语义和适用范围不能只用完成状态表示", "motivation")
add_card(slide, "模型空间", "抽象模型、具体模型、重定时模型和位宽抽象模型并不天然等价。", 0.8, 1.95, 3.7, 1.7)
add_card(slide, "时间范围", "BMC 只覆盖 B_k。无界安全 U 需要额外的 CT 或 k-induction 证书。", 4.8, 1.95, 3.7, 1.7, RGBColor(104, 87, 181))
add_card(slide, "循环依赖", "Assume-Guarantee 契约可能形成同拍环，必须检查严格因果性。", 8.8, 1.95, 3.7, 1.7, RGBColor(196, 126, 53))
add_text(slide, "PCR 的回答", 0.82, 4.35, 2.0, 0.35, 17, BLUE, True)
add_bullets(slide, [
    "把每个验证义务绑定到模型、性质、假设上下文和深度类型。",
    "把每一步证据组合写成带 side-condition 的推导规则。",
    "由小型核验内核重新检查哈希、规则、外部证书和因果约束。",
], 0.85, 4.78, 10.8, 1.55, 15)

# 3. IR
slide = new_slide("PCR 证明 IR", "一个节点表示验证义务，一条边表示带侧条件的约简", "method")
add_text(slide, "Obligation = (ModelHash, PropHash, Γ, δ)", 0.85, 1.85, 5.6, 0.45, 21, BLUE, True)
add_text(slide, "δ ∈ { U, B_k }", 0.9, 2.4, 2.0, 0.3, 15, INK)
add_card(slide, "语义身份", "防止把一个模型上的证据误挂到另一个模型。", 0.85, 3.1, 2.8, 1.3)
add_card(slide, "深度类型", "防止 BMC 结果静默升级成无界结论。", 3.95, 3.1, 2.8, 1.3, RGBColor(104, 87, 181))
add_card(slide, "适用域", "记录假设、性质和证据的可用范围。", 7.05, 3.1, 2.8, 1.3, RGBColor(196, 126, 53))
add_card(slide, "可重放", "核验日志记录每个节点的检查结果。", 10.15, 3.1, 2.35, 1.3, GREEN)
add_text(slide, "简化证明路线", 0.85, 5.1, 2.0, 0.3, 13, MUTED, True)
for x, label_text in [(0.9, "AIGER leaf"), (3.0, "Abstract U"), (5.2, "Simulation"), (7.55, "Original U")]:
    add_label_box(slide, label_text, x, 5.6, 1.7 if label_text != "Simulation" else 1.9, 0.5, LIGHT_BLUE if label_text != "Original U" else BLUE, BLUE if label_text != "Original U" else WHITE, 11)
for x in [2.67, 4.87, 7.2]:
    add_arrow(slide, x, 5.76, 0.27, 0.14)

# 4. Rules
slide = new_slide("三类关键闭合规则", "每类规则都带有明确的可检查前提", "method")
add_card(slide, "Simulation", "Concrete → abstract\n需要初始状态、转移匹配和坏状态映射。", 0.85, 1.9, 3.7, 2.05)
add_card(slide, "Depth promotion", "B_k → U\n只能通过 completeness threshold 或 k-induction。", 4.82, 1.9, 3.7, 2.05, RGBColor(104, 87, 181))
add_card(slide, "Contract causality", "Cycle → valid cycle\n所有环必须具有正时间延迟，延迟边需要 Moore 见证。", 8.79, 1.9, 3.7, 2.05, RGBColor(196, 126, 53))
add_text(slide, "核验内核拒绝的典型错误", 0.85, 4.55, 3.4, 0.3, 15, INK, True)
for i, (name, code) in enumerate([
    ("缺少精化证书", "MISSING_SIDE_CONDITION"),
    ("BMC 冒充无界", "DEPTH_TYPE_VIOLATION"),
    ("零延迟契约环", "CAUSALITY_CYCLE"),
]):
    y = 5.0 + i * 0.55
    add_label_box(slide, "×", 0.88, y, 0.35, 0.35, RGBColor(252, 235, 235), RED, 15)
    add_text(slide, f"{name}  —  {code}", 1.4, y + 0.02, 7.5, 0.3, 13, MUTED)

# 5. setup
slide = new_slide("实验设置", "用真实 AIGER witness 连接求解器和 PCR 内核", "experiment")
add_card(slide, "Benchmark", "5 个 HWMCC24 AIGER 模型\n另有 1 个 Verilog safe-counter 案例。", 0.85, 1.9, 3.6, 1.65)
add_card(slide, "Toolchain", "Yosys → rIC3 → Certifaiger → PCR kernel\nLean 4 用于核心健全性定理。", 4.85, 1.9, 3.6, 1.65, RGBColor(104, 87, 181))
add_card(slide, "Acceptance", "rIC3 返回 UNSAT\nCertifaiger 通过\nPCR 图接受。", 8.85, 1.9, 3.6, 1.65, GREEN)
add_text(slide, "端到端路径", 0.85, 4.25, 1.4, 0.3, 14, MUTED, True)
for x, text_value in [(0.9, "RTL / AIG"), (3.0, "rIC3"), (5.1, "AIGER witness"), (7.65, "Certifaiger"), (10.1, "PCR ACCEPT")]:
    width = 1.45 if text_value != "AIGER witness" else 1.8
    add_label_box(slide, text_value, x, 4.85, width, 0.55, LIGHT_BLUE if text_value != "PCR ACCEPT" else RGBColor(231, 246, 236), BLUE if text_value != "PCR ACCEPT" else GREEN, 11)
for x in [2.45, 4.55, 6.95, 9.55]:
    add_arrow(slide, x, 5.05, 0.28, 0.14)
add_text(slide, "指标包括求解时间、证书状态、PCR 结果、反例拒绝码和 Lean axiom 状态。", 0.9, 6.2, 10.8, 0.35, 13, MUTED)

# 6. benchmark
slide = new_slide("HWMCC24 实测结果", "5 个 benchmark 均完成求解、独立证书检查和 PCR 核验", "results")
add_text(slide, "benchmark", 0.9, 1.82, 2.8, 0.25, 11, MUTED, True)
add_text(slide, "vars / latches / clauses", 3.8, 1.82, 2.6, 0.25, 11, MUTED, True)
add_text(slide, "rIC3 time", 7.0, 1.82, 1.5, 0.25, 11, MUTED, True)
add_text(slide, "PCR", 11.2, 1.82, 0.8, 0.25, 11, MUTED, True)
rows = [
    ("simple_MAC_no_stall", "235 / 27 / 271", 0.02),
    ("vpipe_arb_start", "235 / 27 / 271", 0.03),
    ("simple_MAC_stall", "291 / 27 / 363", 0.05),
    ("vpipe_arb_start_stall", "291 / 27 / 363", 0.05),
    ("3_stage_pipe_nop", "2875 / 199 / 3917", 0.24),
]
for index, (name, shape, value) in enumerate(rows):
    y = 2.25 + index * 0.63
    if index % 2 == 0:
        add_box(slide, 0.82, y - 0.08, 11.7, 0.42, PALE, PALE, False)
    add_text(slide, name, 0.95, y, 2.7, 0.25, 12, INK)
    add_text(slide, shape, 3.8, y, 2.5, 0.25, 12, MUTED)
    add_bar(slide, "", value, 0.24, 6.8, y + 0.03, 0.0, 3.8)
    add_label_box(slide, "PASS", 11.05, y - 0.04, 0.75, 0.35, RGBColor(231, 246, 236), GREEN, 10)
add_text(slide, "总计 5/5。rIC3 日志均以 UNSAT 结束，Certifaiger 返回 0，PCR 返回 ACCEPT。", 0.92, 5.72, 11.0, 0.35, 14, INK, True)
add_text(slide, "数据来源  results/hwmcc-pipeline/20261219T041245Z/", 0.92, 6.25, 8.0, 0.25, 10, MUTED)

# 7. examples
slide = new_slide("标准例子分析", "正例验证闭合规则，反例验证拒绝边界", "results")
add_text(slide, "接受", 1.05, 1.9, 1.0, 0.3, 14, GREEN, True)
add_text(slide, "拒绝", 6.75, 1.9, 1.0, 0.3, 14, RED, True)
accepted = [("case01", "完整 SIMULATION 路线"), ("case08", "合法 k-induction promotion")]
rejected = [
    ("case02", "缺 refinement side-condition"),
    ("case03", "BMC 直接挂到 U"),
    ("case04", "零延迟契约环"),
    ("case05", "精化方向错误"),
    ("case06", "CT bound 不足"),
    ("case07", "延迟边不是 Moore"),
]
for i, (case, desc) in enumerate(accepted):
    y = 2.35 + i * 0.85
    add_label_box(slide, case, 0.95, y, 1.0, 0.42, RGBColor(231, 246, 236), GREEN, 11)
    add_text(slide, desc, 2.15, y + 0.04, 3.7, 0.3, 13, INK)
for i, (case, desc) in enumerate(rejected):
    y = 2.35 + i * 0.58
    add_label_box(slide, case, 6.65, y, 1.0, 0.42, RGBColor(252, 235, 235), RED, 11)
    add_text(slide, desc, 7.85, y + 0.04, 4.3, 0.3, 13, INK)
add_text(slide, "8/8 图的实际 verdict 与预期一致。", 0.95, 5.55, 5.2, 0.35, 14, INK, True)

# 8. RTL
slide = new_slide("RTL 端到端案例", "从 Verilog 到 PCR acceptance 的完整路径", "results")
add_text(slide, "simple_safe_counter.v", 0.9, 1.92, 2.0, 0.3, 14, INK, True)
add_text(slide, "2-bit counter with synchronous reset and defined initial state", 0.9, 2.28, 5.5, 0.3, 12, MUTED)
for x, text_value in [(0.9, "Verilog"), (2.65, "Yosys"), (4.4, "AIGER"), (6.15, "rIC3"), (7.9, "Certifaiger"), (10.15, "PCR")]:
    add_label_box(slide, text_value, x, 3.15, 1.3, 0.55, LIGHT_BLUE if text_value != "PCR" else RGBColor(231, 246, 236), BLUE if text_value != "PCR" else GREEN, 11)
for x in [2.28, 4.03, 5.78, 7.53, 9.48]:
    add_arrow(slide, x, 3.33, 0.27, 0.14)
add_card(slide, "Yosys detail", "同步复位被合法化为普通 DFF + 组合逻辑，随后导出 AIGER。", 0.9, 4.45, 3.5, 1.25)
add_card(slide, "Evidence detail", "rIC3 生成 witness，Certifaiger 独立检查，PCR 再次执行检查。", 4.9, 4.45, 3.5, 1.25, RGBColor(104, 87, 181))
add_card(slide, "Observed result", "Yosys、rIC3、Certifaiger 和 PCR 全部返回成功。", 8.9, 4.45, 3.5, 1.25, GREEN)

# 9. evidence integrity
slide = new_slide("证据完整性检查", "PCR 不直接相信求解器日志，而是重放外部检查", "method")
add_text(slide, "model.aig", 0.95, 2.0, 1.2, 0.3, 13, INK, True, PP_ALIGN.CENTER)
add_text(slide, "witness.aag", 0.95, 3.65, 1.2, 0.3, 13, INK, True, PP_ALIGN.CENTER)
add_label_box(slide, "SHA-256", 2.75, 2.65, 1.35, 0.55, LIGHT_BLUE, BLUE, 12)
add_arrow(slide, 1.95, 2.18, 0.55, 0.16)
add_arrow(slide, 1.95, 3.82, 0.55, 0.16)
add_label_box(slide, "Certifaiger", 5.0, 2.65, 1.65, 0.55, LIGHT_BLUE, BLUE, 12)
add_arrow(slide, 4.25, 2.82, 0.55, 0.16)
add_label_box(slide, "PCR kernel", 7.85, 2.65, 1.65, 0.55, RGBColor(231, 246, 236), GREEN, 12)
add_arrow(slide, 6.85, 2.82, 0.7, 0.16)
add_label_box(slide, "ACCEPT", 10.55, 2.65, 1.3, 0.55, RGBColor(231, 246, 236), GREEN, 12)
add_arrow(slide, 9.65, 2.82, 0.6, 0.16)
add_text(slide, "如果 witness 被修改，哈希检查先返回 EVIDENCE_HASH_MISMATCH。", 2.75, 4.65, 8.5, 0.35, 15, INK, True, PP_ALIGN.CENTER)

# 10. Lean
slide = new_slide("Lean 4 形式化结果", "当前已覆盖三类核心安全推理", "formalization")
for x, title, body in [
    (0.9, "Invariant", "归纳不变式叶子\n推出 Safe"),
    (4.35, "Simulation", "跨状态空间精化\n继承 Safe"),
    (7.8, "Completeness", "BMC + CT\n升级到 U"),
]:
    add_card(slide, title, body, x, 2.05, 2.7, 1.35, BLUE if x == 0.9 else RGBColor(104, 87, 181) if x == 4.35 else RGBColor(196, 126, 53))
    add_arrow(slide, x + 2.85, 2.62, 0.32, 0.15)
add_label_box(slide, "PCRProof.safe", 11.0, 2.38, 1.45, 0.6, RGBColor(231, 246, 236), GREEN, 12)
add_text(slide, "Lean 检查结果", 0.92, 4.35, 2.0, 0.3, 15, INK, True)
add_bullets(slide, [
    "lean/PCRCore.lean 编译通过。",
    "PCRProof.safe does not depend on any axioms。",
    "contract-cycle 和 k-induction 还需要补充形式化。",
], 0.95, 4.78, 9.8, 1.35, 14)

# 11. P0 symbolic refinement
slide = new_slide("P0：符号化精化案例", "固定投影抽象上的第一条异构闭合路线", "results")
for x, text_value in [(0.9, "Concrete U"), (3.05, "SIMULATION_SYMBOLIC"), (6.0, "Abstract U"), (8.2, "LEAF_AIGER"), (10.75, "PCR ACCEPT")]:
    width = 1.55 if text_value not in {"SIMULATION_SYMBOLIC", "PCR ACCEPT"} else 2.25 if text_value == "SIMULATION_SYMBOLIC" else 1.45
    fill = RGBColor(231, 246, 236) if text_value == "PCR ACCEPT" else LIGHT_BLUE
    color = GREEN if text_value == "PCR ACCEPT" else BLUE
    add_label_box(slide, text_value, x, 2.2, width, 0.58, fill, color, 11)
for x in [2.62, 5.52, 8.42, 10.28]:
    add_arrow(slide, x, 2.4, 0.28, 0.14)
add_card(slide, "Concrete RTL", "counter + payload register", 0.9, 3.65, 3.4, 1.25)
add_card(slide, "Abstract RTL", "payload removed\nstate projection retained", 4.95, 3.65, 3.4, 1.25, RGBColor(104, 87, 181))
add_card(slide, "SAT side conditions", "initial · transition · bad-state\nall proved UNSAT by Yosys", 9.0, 3.65, 3.4, 1.25, GREEN)
add_text(slide, "Observed result", 0.92, 5.65, 1.8, 0.3, 14, BLUE, True)
add_text(slide, "The abstract witness is independently checked by Certifaiger, then the PCR kernel replays the symbolic side-condition checker.", 0.92, 6.05, 10.9, 0.45, 15, INK)

# 12. baseline comparison
slide = new_slide("Baseline 对比", "同一投影案例上的结果与篡改响应", "results")
headers = ["方法", "正例", "篡改 refinement", "检查内容"]
rows = [
    ["direct rIC3 + Certifaiger", "ACCEPT", "未适用", "单模型安全 + witness"],
    ["PCR LEAF_AIGER", "ACCEPT", "未适用", "叶子证书 + 哈希复验"],
    ["PCR symbolic composition", "ACCEPT", "REJECT", "叶子 + refinement side-condition"],
    ["naive leaf-only baseline", "ACCEPT", "ACCEPT", "只检查抽象叶子"],
]
table = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(0.85), Inches(1.95), Inches(11.7), Inches(2.65)).table
widths = [3.1, 1.6, 2.0, 4.0]
for index, width in enumerate(widths):
    table.columns[index].width = Inches(width)
for index, header in enumerate(headers):
    cell = table.cell(0, index)
    cell.text = header
    cell.fill.solid(); cell.fill.fore_color.rgb = LIGHT_BLUE
    for paragraph in cell.text_frame.paragraphs:
        paragraph.alignment = PP_ALIGN.CENTER
        for run in paragraph.runs:
            run.font.name = "Aptos"; run.font.size = Pt(11); run.font.bold = True; run.font.color.rgb = BLUE
for row_index, row in enumerate(rows, 1):
    for column_index, value in enumerate(row):
        cell = table.cell(row_index, column_index)
        cell.text = value
        cell.fill.solid(); cell.fill.fore_color.rgb = WHITE if row_index % 2 else PALE
        for paragraph in cell.text_frame.paragraphs:
            paragraph.alignment = PP_ALIGN.CENTER if column_index in (1, 2) else PP_ALIGN.LEFT
            for run in paragraph.runs:
                run.font.name = "Aptos"; run.font.size = Pt(11); run.font.color.rgb = GREEN if value in {"ACCEPT", "REJECT"} else INK
add_text(slide, "对抗性结论", 0.9, 5.05, 1.7, 0.3, 15, BLUE, True)
add_text(slide, "naive baseline 在 refinement 被破坏后仍接受，PCR 返回 SYMBOLIC_REFINEMENT_FAILED。", 0.9, 5.5, 10.9, 0.42, 17, INK, True)
add_text(slide, "Pono / ABC / cvc5 / Carcara 由于当前环境不可用，标记为 NOT TESTED。", 0.9, 6.25, 10.9, 0.3, 12, MUTED)

# 13. conclusion
slide = new_slide("结论与下一步", "首轮实验验证了证据导入、独立核验和规则拒绝机制", "conclusion")
add_card(slide, "已经完成", "5/5 HWMCC AIGER\n8/8 正反例\n9/9 单元测试\nRTL 端到端通过", 0.9, 1.95, 3.55, 2.05, GREEN)
add_card(slide, "当前边界", "真实跨模型精化规模仍小\n契约环尚未接入真实多模块 RTL\nLean 覆盖还不完整", 4.9, 1.95, 3.55, 2.05, RGBColor(196, 126, 53))
add_card(slide, "下一步", "引入真实模型变换\n接入多模块契约环\n扩大 HWMCC / BTOR2 benchmark\n加入 baseline 对比", 8.9, 1.95, 3.55, 2.05, BLUE)
add_text(slide, "研究主张", 0.92, 4.8, 1.5, 0.3, 15, BLUE, True)
add_text(slide, "PCR 把“证明完成”提升为带语义身份、深度类型和独立证据的可检查对象。", 0.92, 5.25, 10.8, 0.45, 19, INK, True)

prs.save(OUTPUT)
print(OUTPUT)
