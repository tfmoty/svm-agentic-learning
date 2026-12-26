"""한 서버 프로세스에서 namespace 유지. 재시작 시 의존 셀 재실행을 명시적으로 기록."""
import hashlib
import io
import json
import math
import time
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def run_cell(n, namespace, output_dir, log):
    if not isinstance(n, int) or not 1 <= n <= 8: raise ValueError('셀 번호는 1~8입니다.')
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    ns = namespace if namespace is not None else {'OUTPUT_DIR':str(output_dir), '_completed':0}
    for prior in range(ns['_completed']+1, n):
        recovered, ns = run_cell(prior, ns, output_dir, log)
        log('dependency_replayed', {'cell':prior, 'reason':'kernel namespace missing', 'source_sha256':recovered['source_sha256']})
    source = (ROOT/'cells'/f'cell{n}.py').read_text(encoding='utf-8')
    buf = io.StringIO()
    start = time.perf_counter()
    with redirect_stdout(buf), redirect_stderr(buf):
        exec(compile(source, f'cells/cell{n}.py', 'exec'), ns)
    ns['_completed'] = max(ns['_completed'],n)
    images = {6:['comparison.png'], 7:['boundary.png'], 8:['confusion.png']}.get(n,[])
    return dict(cell=n, stdout=buf.getvalue(), images=images, explanation=explain_result(n, ns),
                elapsed=round(time.perf_counter()-start,4),
                source_sha256=hashlib.sha256(source.encode()).hexdigest()), ns

def explain_result(n, ns):
    # Called only after successful exec; every measured field comes from that namespace.
    from .content import RESULT_TEMPLATES
    if n == 1:
        counts = ns['np'].bincount(ns['y'])
        values = dict(rows=ns['X'].shape[0], features=ns['X'].shape[1], malignant=int(counts[0]), benign=int(counts[1]))
    elif n == 2:
        values = dict(development=len(ns['dev_idx']), test=len(ns['test_idx']), folds=ns['cv'].n_splits)
    elif n == 3:
        values = dict(raw_std=ns['X_dev'].std(axis=0)[:3].tolist(), scaled_std=ns['Z_dev'].std(axis=0)[:3].round(6).tolist(), fit_rows=int(ns['scale_demo'].n_samples_seen_))
    elif n in (4,5):
        rows = {r['label']: r for r in ns['rows']}
        if n == 4:
            a,b = rows['linear / raw']['cv_mean'],rows['linear / scaled']['cv_mean']
            values = dict(raw_cv=a, scaled_cv=b, delta=b-a)
        else:
            a,b = rows['linear / scaled']['cv_mean'],rows['rbf / baseline']['cv_mean']
            values = dict(linear_cv=a, rbf_cv=b, delta=b-a)
    elif n == 6:
        low = next(r for r in ns['rows'] if r['kernel']=='rbf' and r['C']==1 and r['gamma']==0.001)
        high = next(r for r in ns['rows'] if r['kernel']=='rbf' and r['C']==1 and r['gamma']==10)
        values = dict(low_train=low['train_mean'], low_cv=low['cv_mean'], low_gap=low['train_mean']-low['cv_mean'], high_train=high['train_mean'], high_cv=high['cv_mean'], high_gap=high['train_mean']-high['cv_mean'], count=len(ns['rows']), selected=ns['best']['label'], selected_cv=ns['best']['cv_mean'])
    elif n == 7:
        values = dict(development=len(ns['X_dev']))
    else:
        values = dict(ns['test_result'])
        matrix = values['confusion_matrix']
        values.update(m00=matrix[0][0], m01=matrix[0][1], m10=matrix[1][0], m11=matrix[1][1])
    return RESULT_TEMPLATES[n].format(**values)


def validate_params(data):
    if set(data) != {'kernel','C','gamma','reason'}: raise ValueError('kernel, C, gamma, reason 네 항목만 모두 입력하세요.')
    kernel = data['kernel']
    if kernel not in ('linear','rbf'): raise ValueError('kernel은 linear 또는 rbf입니다.')
    if not isinstance(data['reason'],str) or not data['reason'].strip(): raise ValueError('선택 이유를 직접 작성하세요.')
    if len(data['reason'])>12000: raise ValueError('이유는 12000자 이하입니다.')
    try: C=float(data['C'])
    except (TypeError,ValueError): raise ValueError('C는 수치여야 합니다.') from None
    if isinstance(data['C'],bool) or not math.isfinite(C) or not .001 <= C <= 1000: raise ValueError('C 허용 범위: 0.001~1000')
    gamma=data['gamma']
    if kernel=='linear':
        if gamma!='not_applicable': raise ValueError('linear의 gamma에는 not_applicable을 직접 입력하세요.')
    elif gamma!='scale':
        try: gamma=float(gamma)
        except (TypeError,ValueError): raise ValueError('gamma는 scale 또는 수치입니다.') from None
        if isinstance(data['gamma'],bool) or not math.isfinite(gamma) or not .0001 <= gamma <= 100: raise ValueError('gamma 허용 범위: 0.0001~100')
    return dict(kernel=kernel,C=C,gamma=gamma,reason=data['reason'])

def mini_data():
    from sklearn.datasets import load_wine
    from sklearn.model_selection import train_test_split
    X,y=load_wine(return_X_y=True)
    return train_test_split(X,y,test_size=.25,stratify=y,random_state=2026)

def mini_model(params):
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC
    return Pipeline([('scale',StandardScaler()),('svc',SVC(kernel=params['kernel'],C=params['C'],gamma='scale' if params['kernel']=='linear' else params['gamma']))])

def mini_attempt(data):
    from sklearn.model_selection import StratifiedKFold, cross_validate
    p=validate_params(data)
    X_dev,_,y_dev,_=mini_data()
    scores=cross_validate(mini_model(p),X_dev,y_dev,cv=StratifiedKFold(5,shuffle=True,random_state=23), scoring='balanced_accuracy',return_train_score=True)
    return dict(params=p,cv_mean=float(scores['test_score'].mean()),cv_std=float(scores['test_score'].std()),train_mean=float(scores['train_score'].mean()),dataset='wine',evaluation='development CV only')

def mini_final(attempt):
    from sklearn.metrics import balanced_accuracy_score, f1_score, confusion_matrix
    p=validate_params(attempt['params'])
    X_dev,X_test,y_dev,y_test=mini_data()
    model=mini_model(p).fit(X_dev,y_dev)
    pred=model.predict(X_test)
    return dict(params=p,balanced_accuracy=float(balanced_accuracy_score(y_test,pred)),macro_f1=float(f1_score(y_test,pred,average='macro')),confusion_matrix=confusion_matrix(y_test,pred).tolist(),test_rows=len(y_test),selection='student-selected attempt before holdout evaluation')
