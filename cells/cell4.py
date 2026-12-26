rows = []
def evaluate_candidate(label, kernel, C, gamma='scale', scaled=True):
    model = Pipeline([('scale', StandardScaler() if scaled else 'passthrough'),
                      ('svc', SVC(kernel=kernel, C=C, gamma=gamma))])
    start = time.perf_counter()
    scores = cross_validate(model, X_dev, y_dev, cv=cv,
                            scoring='balanced_accuracy', return_train_score=True)
    model.fit(X_dev, y_dev)
    row = dict(label=label, kernel=kernel, C=C, gamma=gamma, scaled=scaled,
               cv_mean=float(scores['test_score'].mean()),
               cv_std=float(scores['test_score'].std()),
               train_mean=float(scores['train_score'].mean()),
               support_vectors=int(model.named_steps['svc'].n_support_.sum()),
               fit_seconds=round(time.perf_counter()-start, 4))
    rows.append(row)
    return row
for scaled in [False, True]:
    print(json.dumps(evaluate_candidate('linear / '+('scaled' if scaled else 'raw'),
                                       'linear', 1, scaled=scaled), indent=2))
