final_model = Pipeline([('scale', StandardScaler() if best['scaled'] else 'passthrough'),
                        ('svc', SVC(kernel=best['kernel'], C=best['C'], gamma=best['gamma']))])
final_model.fit(X_dev, y_dev)
pred = final_model.predict(X_test)
test_result = dict(selected=best['label'], balanced_accuracy=float(balanced_accuracy_score(y_test,pred)),
                   macro_f1=float(f1_score(y_test,pred,average='macro')),
                   confusion_matrix=confusion_matrix(y_test,pred).tolist(), test_rows=len(y_test))
print(json.dumps(test_result, indent=2))
(OUT / 'test_result.json').write_text(json.dumps(test_result, indent=2), encoding='utf-8')
fig, ax = plt.subplots(figsize=(5,4))
ConfusionMatrixDisplay.from_predictions(y_test,pred,display_labels=data.target_names,ax=ax,colorbar=False)
ax.set_title('One held-out evaluation after CV selection')
fig.tight_layout(); fig.savefig(OUT / 'confusion.png',dpi=140); plt.close(fig)
