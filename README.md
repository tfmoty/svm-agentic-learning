# SVM · 경계의 이유 | 먼저 예측하고 실행하는 학습 앱

> SVM을 이론 → 판단 → 실습 → 직접 설계 순서로 배우는 로컬 웹앱입니다.
> 답을 쓰기 전에는 해설이 열리지 않고, 테스트 점수는 모델을 확정한 뒤 **한 번만** 볼 수 있습니다.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-SVM-F7931E?logo=scikitlearn&logoColor=white)

![첫 이론 화면](docs/live_desktop.png)

## 한눈에 보기

| 단계 | 하는 일 | 다음으로 넘어가는 조건 |
|---|---|---|
| 이론 10장 | 마진, 서포트 벡터, C, 커널, gamma를 도식으로 읽기 | 판단 질문 5개에 이유를 써서 답하기 |
| 실습 8셀 | 유방암 데이터로 SVM 후보 14개 비교 | 셀을 실제로 실행하기 (3개 셀은 결과를 먼저 예측) |
| 설계 과제 | 와인 데이터에서 kernel·C·gamma를 직접 선택 | 2번 이상 시도하고 비교한 이유 쓰기 |
| 기록 | 답변과 실행 결과를 파일로 내보내기 | 선택 사항 |

데이터는 scikit-learn에 내장된 것을 쓰고, 외부 AI API를 호출하지 않습니다.

## 설계에서 신경 쓴 점

- **생각할 시간을 코드로 보장합니다.** 빈 답변으로는 넘어갈 수 없고, 명령줄로 조작해도 같은 규칙이 적용됩니다.
- **데이터 누수를 막습니다.** 표준화는 `Pipeline` 안에서 교차검증 훈련 폴드에만 맞춥니다. 테스트 데이터는 모델 선택에 쓰지 않습니다.
- **채점하는 척하지 않습니다.** 답변의 의미를 자동으로 채점하지 않고, 해설과 검토 기준만 보여 줍니다.
- **기록은 내 컴퓨터에만 남습니다.** 서버는 `127.0.0.1`에서만 열립니다. 메일 발송은 수신자와 첨부 파일을 확인하고 동의 문구를 직접 입력해야만 동작합니다.

## 실습에서 볼 수 있는 결과

유방암 데이터의 개발용 표본에서 5-폴드 교차검증으로 비교한 값입니다.

| 모델 | 훈련 | 교차검증 |
|---|---:|---:|
| 선형, 원본 단위 | 0.966 | 0.950 |
| 선형, 표준화 | 0.985 | 0.964 |
| **RBF, C=1, gamma=scale** | 0.980 | **0.972** |
| RBF, C=1, gamma=10 | 1.000 | 0.500 |

지표는 balanced accuracy입니다. gamma를 10으로 키우면 훈련 점수는 만점인데 교차검증은 0.5로 떨어져, 과적합을 직접 볼 수 있습니다. 교차검증으로 고른 RBF 모델의 최종 테스트 점수는 0.979(143개 표본)입니다. 교육용 예제이므로 진단에 쓸 수 없습니다.

![후보 14개의 교차검증 점수](docs/comparison.png)

## 실행

Python 3.11에서 확인했습니다.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python start.py
```

`http://127.0.0.1:8765/`가 열립니다. 종료는 `Ctrl+C`이고, 다시 실행하면 멈춘 곳부터 이어집니다. 설치 없이 이론만 보려면 `theory.html`을 브라우저로 여세요.

학습 기록을 내보내려면 서버를 끈 뒤 실행합니다. 파일만 만들고 전송하지 않습니다.

```bash
python scripts/record.py export --student-id 20260001 --name 이름 --recipient me@example.com
```

## 저장소 구성

| 경로 | 내용 |
|---|---|
| `start.py`, `web/` | 로컬 서버 실행, 화면 |
| `svm_lab/` | 학습 진행 규칙, 이론·질문 내용, 기록 저장, 내보내기 |
| `cells/` | 실습 코드 8개 (노트북과 앱이 같은 코드를 사용) |
| `SVM_practice.ipynb`, `lesson_script.md`, `theory.html` | `scripts/build_materials.py`가 만드는 자료 |
| `scripts/agent.py`, `SKILL.md` | AI 에이전트가 수업을 진행할 때 쓰는 명령과 규칙 |
| `tests/`, `scripts/smoke_test.py` | 단위 테스트, 브라우저·노트북 전체 점검 |

## 테스트

```bash
python -m unittest discover -s tests
pip install -r requirements-dev.txt
python -m playwright install chromium
python scripts/smoke_test.py
```

macOS와 Chromium에서 확인했습니다. Windows, Linux, Safari와 실제 메일 발송은 확인하지 않았습니다.

## 만든 과정

대학 머신러닝 수업 과제로, AI 코딩 도구를 활용해 만들었습니다. 고정 대본과 이벤트 기록 방식은 수업 실습 자료를 참고했습니다.
