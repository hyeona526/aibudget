# AIBudgetCopy — 대한민국 세부사업 예산 분석용 공개 데이터

[클사무관의 예산 프리즘](https://lloydknam.github.io/AIBudget/)이 모은 **예산·결산·세부사업설명자료·성과보고서**를 앱 없이 **분석용 CSV**로만 모아 둔 저장소입니다.
출처·수집 시점·파일 구성을 한눈에 보려면 **[소개 페이지](https://lloydknam.github.io/AIBudgetCopy/)** 를 보세요.
이 데이터로 [TVET 예산 지도](https://lloydknam.github.io/AIBudget/lab/TVET/) 같은 나만의 예산 분석 페이지를 만들어 보세요.

> 📊 **[직업훈련·평생교육·기술교육 예산 지도](tvet/)** — 전 부처 관련 세부사업을 분류·부처·추이·증감·대상·집행·성과로 본 분석 페이지 (`tvet/build.py`로 다시 만들 수 있음)

> ⚠️ 공개자료를 가공한 **비공식 데이터**입니다. 추출·매칭 과정에서 오류가 있을 수 있으니, 보고서·기사 등에 쓸 때는 반드시 원출처(열린재정, 각 부처 설명자료·성과보고서)와 기준일을 확인하세요.

## 무엇이 들어 있나

| 파일 | 내용 | 단위 | 행 수 |
|---|---|---|---:|
| `data/projects.csv` | 세부사업 목록 (부처·회계·분야·프로그램·단위사업) | – | 11,912 |
| `data/budget.csv` | 세부사업 예산 2024~2027, 정부안·국회확정 (긴 표) | 억원 | 68,988 |
| `data/settlement_unit.csv` | 단위사업 결산 2023~2025 (예산현액·지출·이월·불용·집행률) | 억원 | 8,316 |
| `data/desc_summary.csv` | 2027 세부사업설명자료 요약 (지원형태·보조율·수혜자·사업목적·사업내용) | 백만원 | 8,333 |
| `data/desc_items.csv` | 내역사업별 예산 (2026 예산, 2027 정부안) | 백만원 | 28,305 |
| `data/desc_text.jsonl.gz` | 설명자료 전문 텍스트 (키워드 검색용) | – | 8,333 |
| `data/perf_*.csv` | 2025회계연도 성과보고서: 집행, 성과지표·목표·실적, 목표 변경 | 표마다 다름 | 약 3만 |
| `data/meta.json` | 버전, 내보낸 시각, 원출처 | – | – |

열 설명은 **[DATA.md](DATA.md)** 에 있습니다. 모든 세부사업 단위 표는 **`id`(예: `B00230`)** 하나로 이어집니다.

## 쓰는 방법 3가지

**① 내 분석 페이지 만들기 (추천)**
1. 이 페이지 오른쪽 위 **Use this template → Create a new repository**
2. 내 레포에서 `starter/index.html`을 고친다 (키워드, 차트, 문구)
3. Settings → Pages → Branch `main` / `/(root)` 저장 → `https://<내아이디>.github.io/<레포>/starter/` 에서 확인

**② 이미 있는 페이지에서 데이터만 불러오기** — 버전을 고정한 주소를 쓰면 원본이 갱신돼도 내 페이지가 깨지지 않습니다.
```js
const url = "https://cdn.jsdelivr.net/gh/lloydknam/AIBudgetCopy@v2027.1/data/budget.csv";
const text = await (await fetch(url)).text();
```

**③ 엑셀·파이썬으로 분석하기** — [Releases](../../releases)에서 zip 하나를 내려받거나:
```python
import pandas as pd
base = "https://cdn.jsdelivr.net/gh/lloydknam/AIBudgetCopy@v2027.1/data/"
prj = pd.read_csv(base + "projects.csv")
bud = pd.read_csv(base + "budget.csv")
df = bud.merge(prj, on="id")
df[(df["연도"] == 2027) & (df["기준"] == "국회확정")].groupby("부처")["금액_억원"].sum().sort_values()
```

## Claude에게 이렇게 맡겨 보세요

> 이 레포의 `data/` CSV(DATA.md 참고)로 **청년 고용** 관련 세부사업을 찾아, 부처별·유형별 구성과 2026→2027 증감을 보여주는 분석 페이지를 `starter/index.html`을 바탕으로 만들어 줘. 키워드는 사업명·내역사업·사업목적에서 찾고, 표 맨 아래에 전체 목록과 CSV 내려받기를 넣어 줘.

## 출처와 라이선스

- 원자료: [열린재정](https://www.openfiscaldata.go.kr) Open API·재정상세통계, 2027년 예산안 각 부처 세부사업설명자료, 2025회계연도 각 부처 성과보고서
- 가공 데이터(`data/`): **CC BY 4.0** — 자유롭게 쓰되 "AIBudgetCopy(lloydknam)"과 원출처를 함께 표시해 주세요.
- 코드(`starter/` 등): **MIT**
- 버전 기록은 [Releases](../../releases)를 보세요.

<sub>Lloyd's Balcony Lab* · with claude · [GitHub(@lloydknam)](https://github.com/lloydknam) &nbsp; <sup>*아직 실험 중</sup></sub>
