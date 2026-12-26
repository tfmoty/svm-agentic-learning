dev_idx, test_idx = train_test_split(np.arange(len(y)), test_size=0.25,
                                     stratify=y, random_state=42)
X_dev, X_test = X[dev_idx], X[test_idx]
y_dev, y_test = y[dev_idx], y[test_idx]
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=17)
print(json.dumps({'development':len(dev_idx), 'locked_test':len(test_idx),
                  'cv_folds':cv.n_splits, 'seed_split':42, 'seed_cv':17}, indent=2))
