"""
Generate training curve figures for the final report.
Produces: figures/training_curves.pdf
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# Data from stdout logs (Test metrics every 10 epochs)
beauty_epochs = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
beauty_hr = [0.0881, 0.0891, 0.0888, 0.0893, 0.0894, 0.0880, 0.0895, 0.0887, 0.0881, 0.0886, 0.0884]
beauty_ild = [None, 0.5685, 0.5691, 0.5660, 0.5672, 0.5686, 0.5669, 0.5696, 0.5700, 0.5691, 0.5703]

sports_epochs = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
sports_hr = [0.0518, 0.0518, 0.0523, 0.0518, 0.0522, 0.0517, 0.0516, 0.0524, 0.0519, 0.0515, 0.0521]
sports_ild = [None, 0.5751, 0.5741, 0.5768, 0.5741, 0.5720, 0.5732, 0.5733, 0.5728, 0.5768, 0.5748]

# ILD epochs (skip epoch 0 since no ILD data)
ild_epochs = beauty_epochs[1:]
beauty_ild_vals = beauty_ild[1:]
sports_ild_vals = sports_ild[1:]

# Style
plt.rcParams.update({
    'font.family': 'serif',
    'font.size': 11,
    'axes.grid': True,
    'grid.alpha': 0.3,
    'figure.dpi': 150,
})

fig, axes = plt.subplots(2, 2, figsize=(12, 8))

# Beauty HR@10
ax = axes[0, 0]
ax.plot(beauty_epochs, beauty_hr, 'o-', color='#2196F3', linewidth=2, markersize=5, label='SRS')
ax.axhline(y=0.0899, color='#FF5722', linestyle='--', linewidth=1.5, label='Bài báo gốc (0.0899)')
ax.axhline(y=0.0959, color='#4CAF50', linestyle=':', linewidth=1.5, label='ICSRec greedy (0.0959)')
ax.set_xlabel('Epoch')
ax.set_ylabel('HR@10')
ax.set_title('(a) HR@10 — Amazon Beauty')
ax.legend(fontsize=9, loc='lower left')
ax.set_ylim([0.085, 0.100])

# Beauty ILD
ax = axes[0, 1]
ax.plot(ild_epochs, beauty_ild_vals, 's-', color='#9C27B0', linewidth=2, markersize=5, label='SRS')
ax.axhline(y=0.5622, color='#FF5722', linestyle='--', linewidth=1.5, label='Bài báo gốc (0.5622)')
ax.axhline(y=0.5126, color='#4CAF50', linestyle=':', linewidth=1.5, label='ICSRec greedy (0.5126)')
ax.set_xlabel('Epoch')
ax.set_ylabel('ILD')
ax.set_title('(b) ILD — Amazon Beauty')
ax.legend(fontsize=9, loc='lower left')
ax.set_ylim([0.50, 0.58])

# Sports HR@10
ax = axes[1, 0]
ax.plot(sports_epochs, sports_hr, 'o-', color='#2196F3', linewidth=2, markersize=5, label='SRS')
ax.axhline(y=0.0518, color='#4CAF50', linestyle=':', linewidth=1.5, label='ICSRec greedy (0.0518)')
ax.set_xlabel('Epoch')
ax.set_ylabel('HR@10')
ax.set_title('(c) HR@10 — Amazon Sports')
ax.legend(fontsize=9, loc='lower left')
ax.set_ylim([0.049, 0.055])

# Sports ILD
ax = axes[1, 1]
ax.plot(ild_epochs, sports_ild_vals, 's-', color='#9C27B0', linewidth=2, markersize=5, label='SRS')
ax.axhline(y=0.5700, color='#4CAF50', linestyle=':', linewidth=1.5, label='ICSRec greedy (0.5700)')
ax.set_xlabel('Epoch')
ax.set_ylabel('ILD')
ax.set_title('(d) ILD — Amazon Sports')
ax.legend(fontsize=9, loc='lower left')
ax.set_ylim([0.56, 0.58])

plt.tight_layout()
plt.savefig('d:/TTCN/Documents/final_report/figures/training_curves.pdf', bbox_inches='tight')
plt.savefig('d:/TTCN/Documents/final_report/figures/training_curves.png', bbox_inches='tight', dpi=150)
print("Saved training_curves.pdf and .png")
