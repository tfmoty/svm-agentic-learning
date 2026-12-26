from pathlib import Path
import json
import time
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.metrics import balanced_accuracy_score, f1_score, confusion_matrix, ConfusionMatrixDisplay

OUT = Path(globals().get('OUTPUT_DIR', 'outputs'))
OUT.mkdir(parents=True, exist_ok=True)
data = load_breast_cancer()
X, y = data.data, data.target
print(json.dumps({'dataset':'breast_cancer', 'shape':list(X.shape),
 'classes':dict(zip(data.target_names.tolist(), np.bincount(y).tolist()))}, indent=2))
