# Demonstration only. Model evaluation uses a fresh scaler inside each Pipeline.
scale_demo = StandardScaler().fit(X_dev)
Z_dev = scale_demo.transform(X_dev)
print(json.dumps({'raw_std_first3':X_dev.std(axis=0)[:3].tolist(),
                  'scaled_std_first3':Z_dev.std(axis=0)[:3].round(6).tolist(),
                  'scaler_fit_rows':int(scale_demo.n_samples_seen_)}, indent=2))
