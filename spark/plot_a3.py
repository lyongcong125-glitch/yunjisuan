"""
A-3 性能对比图: 运行时间柱状图 + 实测vs理论加速比双折线图
"""
import matplotlib.pyplot as plt
import matplotlib
import matplotlib.font_manager as fm
import numpy as np

fonts = [f.name for f in fm.fontManager.ttflist]
cn_font = None
for f in ['Microsoft YaHei', 'SimHei', 'KaiTi', 'Noto Sans CJK SC']:
    if f in fonts:
        cn_font = f
        break
if cn_font:
    matplotlib.rcParams['font.sans-serif'] = [cn_font, 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False

# ===== 实测数据 =====
labels = ['Pandas\n(Single)', 'PySpark\n(1 Exec)', 'PySpark\n(2 Exec)']
times = [0.61, 9.16, 9.43]
speedup_actual = [times[0]/t for t in times]  # Pandas 为基准
f_estimated = 0.85

# ===== Amdahl 理论数据 (以 PySpark 1 为基准 p=1) =====
p_values = [1, 2, 4, 8, 16]
T_serial = 9.16
speedup_theory = [1 / ((1 - f_estimated) + f_estimated / p) for p in p_values]
p_actual = [1, 2]
speedup_measured = [1.0, T_serial / 9.43]

# ===== 绘图 =====
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
fig.suptitle(f'A-3 Performance Comparison: GROUP BY Aggregation (58,665 rows)', fontsize=13, fontweight='bold')

# ---- 左图: 运行时间柱状图 ----
colors = ['#4ECDC4', '#FF6B6B', '#FF6B6B']
bars = ax1.bar(labels, times, color=colors, width=0.5)
ax1.set_ylabel('Execution Time (s)', fontsize=12)
ax1.set_title('Execution Time Comparison', fontsize=13)
for bar, t in zip(bars, times):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.2,
             f'{t:.2f}s', ha='center', fontsize=11, fontweight='bold')
ax1.grid(axis='y', alpha=0.3)

# ---- 右图: 实测 vs Amdahl 理论加速比双折线图 ----
ax2.plot(p_values, speedup_theory, 's--', color='#45B7D1', linewidth=2,
         markersize=8, label=f'Amdahl Theory (f={f_estimated})')
ax2.plot(p_actual, speedup_measured, 'o-', color='#FF6B6B', linewidth=2,
         markersize=10, label='Actual Speedup')
ax2.set_xlabel('Number of Executors (p)', fontsize=12)
ax2.set_ylabel('Speedup S(p)', fontsize=12)
ax2.set_title('Actual vs Amdahl Theory Speedup', fontsize=13)
ax2.legend(fontsize=10, loc='upper left')
ax2.grid(True, alpha=0.3)
ax2.set_xticks(p_values)

# 在图上标注实测和理论的差距
ax2.annotate(f'Actual S(2)={speedup_measured[1]:.3f}\nTheory S(2)={speedup_theory[1]:.2f}',
             xy=(2, speedup_measured[1]), xytext=(3.5, speedup_measured[1] * 1.8),
             arrowprops=dict(arrowstyle='->', color='red'), fontsize=9, color='red')
ax2.annotate(f'Theory S(4)={speedup_theory[2]:.2f}\nTheory S(8)={speedup_theory[3]:.2f}',
             xy=(4, speedup_theory[2]), xytext=(5.5, speedup_theory[2] * 1.05),
             arrowprops=dict(arrowstyle='->', color='blue'), fontsize=9, color='blue')

# 底部Amdahl分析文本
analysis_text = (
    f"Amdahl: S(p) = 1 / [(1-f) + f/p]    f = {f_estimated}\n"
    f"S(2) theory = {speedup_theory[1]:.2f}, actual = {speedup_measured[1]:.3f}\n"
    f"Causes: Small data (58k rows), JVM startup ~3-5s,\n"
    f"serialization overhead, task scheduling delay."
)
ax2.text(0.5, -0.22, analysis_text, transform=ax2.transAxes, fontsize=10,
         ha='center', va='top', family='monospace',
         bbox=dict(boxstyle='round', facecolor='#F5F5F5', alpha=0.8))

plt.tight_layout()
plt.savefig('d:/VSC/Docker/keshe/perf_comparison.png', dpi=150, bbox_inches='tight')
print("图表已保存: perf_comparison.png")
print(f"\nAmdahl 分析:")
print(f"  可并行比例 f = {f_estimated}")
print(f"  实测 S(2) = {speedup_measured[1]:.3f}")
print(f"  理论 S(2) = {speedup_theory[1]:.2f}")
print(f"  理论 S(4) = {speedup_theory[2]:.2f}")
print(f"  理论 S(8) = {speedup_theory[3]:.2f}")
