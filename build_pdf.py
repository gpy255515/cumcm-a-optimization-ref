# -*- coding: utf-8 -*-
"""Build cumcm-optimization-reference.pdf with reportlab (Chinese CID + Courier)."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont

pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
CN = 'STSong-Light'

styles = getSampleStyleSheet()
H1 = ParagraphStyle('H1', fontName=CN, fontSize=18, leading=22, spaceAfter=4, textColor=colors.HexColor('#10243f'))
META = ParagraphStyle('META', fontName=CN, fontSize=9.5, leading=13, textColor=colors.HexColor('#5b6472'), spaceAfter=10)
H2 = ParagraphStyle('H2', fontName=CN, fontSize=13.5, leading=17, textColor=colors.HexColor('#0a6cff'),
                    spaceBefore=12, spaceAfter=6)
NAME = ParagraphStyle('NAME', fontName=CN, fontSize=12, leading=15, textColor=colors.HexColor('#9a6a00'), spaceAfter=1)
CAT = ParagraphStyle('CAT', fontName=CN, fontSize=9, leading=12, textColor=colors.HexColor('#5b6472'), spaceAfter=4)
BODY = ParagraphStyle('BODY', fontName=CN, fontSize=9.5, leading=13.5, spaceAfter=2)
TIP = ParagraphStyle('TIP', fontName=CN, fontSize=9, leading=12.5, textColor=colors.HexColor('#10243f'),
                     backColor=colors.HexColor('#eef4ff'), borderPadding=5, spaceBefore=3, spaceAfter=2)
CODE = ParagraphStyle('CODE', fontName='Courier', fontSize=8.2, leading=11, textColor=colors.HexColor('#d6f5e0'),
                      backColor=colors.HexColor('#0f1117'), borderPadding=6, spaceAfter=4)
TH = ParagraphStyle('TH', fontName=CN, fontSize=8.5, leading=11, textColor=colors.white)
TD = ParagraphStyle('TD', fontName=CN, fontSize=8.5, leading=11)
TDF = ParagraphStyle('TDF', fontName=CN, fontSize=8.5, leading=11, textColor=colors.HexColor('#9a6a00'))

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def code(txt):
    return Paragraph(esc(txt).replace('\n', '<br/>'), CODE)

def ptable(rows):
    data = [[Paragraph(esc(r[0]), TH if i == 0 else TDF),
             Paragraph(esc(r[1]), TD if i else TH),
             Paragraph(esc(r[2]), TD if i else TH)] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[28*mm, 52*mm, 75*mm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0a6cff')),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#c8d2e0')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f4f8fd')]),
        ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    return t

story = []
story.append(Paragraph('国赛 A 题优化算法参考卡', H1))
story.append(Paragraph('选型决策树 + 7 类算法核心公式与参数 ｜ 全国大学生数学建模竞赛 A 题备赛', META))

# ---- decision tree (ASCII, zero-glyph-risk) ----
story.append(Paragraph('一、选型决策树', H2))
tree = (
"[多目标 (>=2 冲突指标)? ]\n"
"  |-- 是 --> NSGA-II (多目标)\n"
"  '-- 否 --> [可解析梯度·光滑·约束明确? ]\n"
"                |-- 是 --> SQP (fmincon / SLSQP)\n"
"                '-- 否 --> [含离散/组合变量? ]\n"
"                          |-- 是 --> GA 或 SA (组合/布局)\n"
"                          '-- 否 --> [连续变量·维度? ]\n"
"                                    |-- 1维 --> 黄金分割\n"
"                                    |-- <=3维 --> 网格搜索 (+SQP/PSO 精修)\n"
"                                    '-- 中高维 --> [追求? ]\n"
"                                              |-- 快/简单 --> PSO\n"
"                                              |-- 高精度 --> DE\n"
"                                              '-- 多峰/抗局部 --> SA 或 PSO+扰动"
)
story.append(code(tree))

# ---- 7 algorithms ----
story.append(Paragraph('二、7 类算法：核心公式与参数', H2))

algs = [
 ("1. PSO 粒子群", "群体智能 · 单目标 · 无梯度",
  "v_i = w*v_i + c1*r1*(pbest_i - x_i) + c2*r2*(gbest - x_i)\n"
  "x_i = x_i + v_i            # clamp |v| <= v_max\n"
  "# w linear decay 0.9->0.4; r1,r2 in [0,1]; .* element-wise",
  [["参数","典型值","说明"],
   ["惯性 w","0.9->0.4 递减","或固定 0.72"],
   ["c1, c2","各 2.0","或 c1:2.5->0.5, c2:0.5->2.5"],
   ["种群 N","20-50","高维可到 80"],
   ["代数","100-500","-"],
   ["v_max","0.2*(ub-lb)","防飞出边界"]],
  "定位题最常用：用 PSO 给 UKF 的 Q/R 或 CTRV 过程噪声寻优（目标=RMSE 黑箱）。"),

 ("2. GA 遗传算法 (实数 SBX)", "进化 · 单目标 · 天然处理离散/组合",
  "SBX 交叉:  child = 0.5[(1+beta)*x_a + (1-beta)*x_b]\n"
  "  beta = (2u)^(1/(etac+1))          if u <= 0.5\n"
  "         (1/(2(1-u)))^(1/(etac+1))  if u > 0.5\n"
  "多项式变异: x' = x + delta*(b-a)\n"
  "选择: 锦标赛 (size 2-5)",
  [["参数","典型值","说明"],
   ["种群 N","50-200","-"],
   ["交叉 pc","0.8-0.9","-"],
   ["变异 pm","1/D (D=维数)","或 0.01-0.1"],
   ["指数 etac/etam","15-20 / 20","越大子代越近父代"],
   ["代数","100-500","-"]],
  None),

 ("3. SA 模拟退火", "元启发式 · 单目标 · 抗局部最优",
  "Metropolis 接受:\n"
  "  if d <= 0: accept\n"
  "  else: accept with P = exp(-d/T)      # rand < P 则接受\n"
  "降温:  T_{k+1} = alpha*T_k           (几何, alpha=0.85-0.98)\n"
  "        T_k = T0/(1+beta*k)           (对数, 理论保证但慢)",
  [["参数","典型值","说明"],
   ["初温 T0","使初始接受率~0.7-0.9","T0 = -d_avg/ln(0.8)"],
   ["衰减 alpha","0.85-0.98","几何降温"],
   ["链长 L","10-100*D","每温度迭代次数"],
   ["终止","T<T_min 或无改进","-"]],
  None),

 ("4. DE 差分进化 (rand/1)", "进化 · 单目标 · 连续高精度",
  "变异:  v_i = x_r1 + F*(x_r2 - x_r3)      # r1,r2,r3 互异\n"
  "交叉:  u_i,j = v_i,j  if rand_j <= CR or j=j_rand;  else x_i,j\n"
  "选择:  x_i = u_i   if f(u_i) <= f(x_i);  else 保留 x_i",
  [["参数","典型值","说明"],
   ["缩放 F","0.5 (0.4-0.8)","太小慢, 太大震荡"],
   ["交叉 CR","0.9 (0.1-0.9)","高维调低"],
   ["种群 NP","5D-10D (>=4)","D=维数"],
   ["代数","100-500","-"],
   ["变体","DE/rand/1","best/1 快但易早熟"]],
  None),

 ("5. NSGA-II (多目标)", "进化 · 多目标 · 输出 Pareto 前沿",
  "拥挤度 (同前沿第 i 个体):\n"
  "  cd_i = sum_m (f_m(i+1) - f_m(i-1)) / (f_m^max - f_m^min)\n"
  "选择: 二元锦标赛比较 (rank, cd)\n"
  "  rank 小者胜; 平则 cd 大者胜\n"
  "交叉/变异: 同 GA 的 SBX + 多项式变异",
  [["参数","典型值","说明"],
   ["种群 N","50-200","-"],
   ["代数","100-500","-"],
   ["etac / etam","15-20 / 20","同 GA"],
   ["pc / pm","0.9 / 1/D","-"]],
  "出现\"精度<->耗时\"\"效率<->成本\"等权衡时首选; 前沿出后再用 TOPSIS 选折衷点。"),

 ("6. SQP 序列二次规划", "梯度 · 单目标 · 约束优化 (需梯度)",
  "第 k 步解 QP 子问题:\n"
  "  min_d    grad f_k^T d + 1/2 d^T B_k d\n"
  "  s.t.    c_e(x_k) + grad c_e(x_k)^T d = 0     (等式)\n"
  "          c_i(x_k) + grad c_i(x_k)^T d <= 0     (不等式)\n"
  "更新:  x_{k+1} = x_k + a_k*d_k;  B 用 BFGS 修正\n"
  "实战:  fmincon('sqp') / scipy SLSQP",
  [["参数","典型值","说明"],
   ["容差","1e-6","-"],
   ["B0","I (单位阵)","Hessian 近似初值"],
   ["线搜索","Armijo","-"],
   ["初值 x0","需合理","非凸易陷局部"]],
  None),

 ("7. 网格 / 黄金分割", "确定性 · 单目标 · 低维/一维",
  "网格:  x_j = a_j + i_j*(b_j-a_j)/N_j, 全网格求值后局部加密\n"
  "黄金分割 (一维单峰):  rho = (sqrt(5)-1)/2 ~= 0.618\n"
  "  x1 = b - rho*(b-a),  x2 = a + rho*(b-a)\n"
  "  if f(x1) < f(x2): a = x1   else b = x2\n"
  "  重复至 b-a < eps",
  [["参数","典型值","说明"],
   ["每维点数 N_j","20-50","维度灾难 >3 维勿用"],
   ["rho","0.618","黄金比"],
   ["容差 eps","1e-4 - 1e-6","-"]],
  "常作\"粗搜 + SQP/PSO 精修\"组合拳的第一步。"),
]

for name, cat, fml, params, tip in algs:
    blk = [Paragraph(name, NAME), Paragraph(cat, CAT), code(fml), ptable(params)]
    if tip:
        blk.append(Paragraph(tip, TIP))
    blk.append(Spacer(1, 6))
    story.append(KeepTogether(blk))

doc = SimpleDocTemplate('cumcm-optimization-reference.pdf', pagesize=A4,
                        leftMargin=15*mm, rightMargin=15*mm, topMargin=14*mm, bottomMargin=14*mm,
                        title='国赛A题优化算法参考卡', author='cumcm-ref')
doc.build(story)
print('PDF built: cumcm-optimization-reference.pdf')
