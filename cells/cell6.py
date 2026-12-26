for C in [0.1, 1, 10]:
    for gamma in [0.001, 0.1, 10]:
        evaluate_candidate(f'rbf C={C} gamma={gamma}', 'rbf', C, gamma)
for C in [0.1, 10]:
    evaluate_candidate(f'linear C={C}', 'linear', C)
# Stable tie rule: first candidate with maximal CV mean. Never consult the test set.
best = max(rows, key=lambda row: row['cv_mean'])
print(json.dumps({'comparison':rows, 'selected_by_cv':best}, indent=2))
(OUT / 'comparison.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
fig, ax = plt.subplots(figsize=(10, 5.5))
positions = np.arange(len(rows))
ax.errorbar([r['cv_mean'] for r in rows], positions,
            xerr=[r['cv_std'] for r in rows], fmt='o', color='#137b70', capsize=3)
ax.set_yticks(positions, [r['label'] for r in rows], fontsize=8)
ax.set_xlabel('Balanced accuracy: CV mean +/- fold standard deviation')
ax.set_title('Development set only | same 5 folds | no test-based selection')
ax.grid(axis='x', alpha=.2)
fig.tight_layout(); fig.savefig(OUT / 'comparison.png', dpi=140); plt.close(fig)
