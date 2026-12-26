# Two-feature teaching model; not the full-feature evaluation model.
features = [0, 1]
X2 = X_dev[:, features]
lo = X2.min(axis=0)-1; hi = X2.max(axis=0)+1
xx, yy = np.meshgrid(np.linspace(lo[0], hi[0], 160), np.linspace(lo[1], hi[1], 160))
fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharex=True, sharey=True)
for ax, gamma in zip(axes, [0.01, 0.5, 10]):
    model2 = Pipeline([('scale', StandardScaler()), ('svc', SVC(C=1, gamma=gamma))])
    model2.fit(X2, y_dev)
    zz = model2.decision_function(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)
    ax.contourf(xx, yy, zz > 0, alpha=.2, cmap='coolwarm')
    ax.contour(xx, yy, zz, levels=[-1, 0, 1], colors=['#888','#222','#888'],
               linestyles=['--','-','--'], linewidths=1)
    ax.scatter(X2[:,0], X2[:,1], c=y_dev, cmap='coolwarm', s=9)
    sv = X2[model2.named_steps['svc'].support_]
    ax.scatter(sv[:,0], sv[:,1], facecolors='none', edgecolors='#444', s=30, linewidths=.5)
    ax.set_title(f'RBF C=1, gamma={gamma}')
    ax.set_xlabel(data.feature_names[0])
axes[0].set_ylabel(data.feature_names[1])
fig.suptitle('Teaching projection: development samples, two features only')
fig.tight_layout(); fig.savefig(OUT / 'boundary.png', dpi=140); plt.close(fig)
print('boundary.png: three REAL fitted 2D models; rings = support vectors; dashed = decision +/-1.')
print('For nonlinear kernels the dashed spacing is not Euclidean margin width in this plot.')
