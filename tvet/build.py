"""직업훈련·평생교육·기술교육 관련 세부사업 추출·분류 → tvet/data.json, tvet/tvet_projects.csv

실행:  python3 tvet/build.py   (레포 최상위에서)
분류 규칙은 아래 RULES / PARTIAL / EXCLUDE 에 모두 적혀 있어, 고치고 다시 돌리면 페이지가 갱신된다.
"""
import gzip, json, re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"
OUT = ROOT / "tvet"

CATS = {
    "train":  ("구직자·재직자 직업훈련", "핵심"),
    "vuln":   ("취약계층·전직 직업훈련", "핵심"),
    "school": ("직업계고·전문대·폴리텍", "핵심"),
    "life":   ("평생교육", "핵심"),
    "sector": ("분야별 직무·기능인력 양성", "핵심"),
    "infra":  ("훈련·자격 인프라", "핵심"),
    "adv":    ("첨단·디지털 인재양성", "확장"),
    "univ":   ("대학 산학협력·지역인재", "확장"),
}

# ── 제외: 공무원·군·경찰·소방 교육, 체육 훈련, 연구비·장학금 등 (훈련/인재 키워드에 걸려도 대상 아님)
EXCLUDE_MIN = {"국방부", "방위사업청", "경찰청", "소방청", "해양경찰청", "인사혁신처", "대법원", "병무청"}
EXCLUDE_RE = re.compile(
    r"행정효율|행정능률|능력개발$|성과관리및능력개발|기본경비|인건비\(|연수원운영|인재개발원|교육원|국외훈련|외교|"
    r"재난|비상대비|민방위|훈련시설|훈련장|훈련센터|국가대표|선수|직불|전직대통령|헌정회|사회복무요원|실업급여|"
    r"조기재취업|과학관|영재|장학금|기숙사|연구 ?운영비|포상|사기진작|협동조합|한림원|학술연구|청소년단|초중고|"
    r"경진대회|오픈소스|공공구매|해외인재유치|신진연구자|연구활력|연구산업|기술사|시뮬레이터|법학전문|휴머노이드|"
    r"검사|공소청|청년교류|세종문해상|소프트웨어인재양성기반구축|사회복지 교육훈련|간호조무사|창업"
)

# ── 사업 전체를 포함하는 규칙: (분류, 부처 조건 또는 None, 이름 정규식[세부사업+단위사업+프로그램])
RULES = [
    # 고용노동부 직업능력개발
    ("infra",  "고용노동부", r"한국산업인력공단운영|한국산업인력공단\(정보화\)|심사평가|직업능력개발인프라|숙련기술|훈련매체|직업능력연구원|직업능력개발사업운영|근로자능력개발사업운영|내일배움카드운영지원"),
    ("school", "고용노동부", r"폴리텍|기술교육대학교운영"),
    ("vuln",   "고용노동부", r"장애인직업능력|장애인기능경기"),
    ("train",  "고용노동부", r"직업능력개발|내일배움|일학습|사업주직업훈련|컨소시엄|고졸인력|훈련생계비"),
    ("infra",  "국무조정실", r"한국직업능력연구원"),
    # 미래대응기금(기획예산처) 이관분
    ("school", "기획예산처", r"폴리텍|한국기술교육대학교"),
    ("life",   "기획예산처", r"지역평생교육|리턴투"),
    ("univ",   "기획예산처", r"산학연협력 고도화|대학생 첫경력"),
    ("adv",    "기획예산처", r"인재양성|인력양성|산업혁신인재성장|인재활용|AI중심대학|AI fellow"),
    ("school", "기획재정부", r"폴리텍"),
    ("adv",    "기획재정부", r"인재양성"),
    # 교육부
    ("infra",  "교육부", r"국가직무능력표준|자격체계|취업통계"),
    ("school", "교육부", r"평생직업교육 체제 구축.*가상실험실습|가상실험실습"),
    ("life",   "교육부", r"평생직업교육 체제 구축|평생교육|평생학습|문해"),
    ("school", "교육부", r"전문대학|고등직업교육|마이스터|고졸|직업계고|고교 취업연계|현장실습 기업현장|학교기업|중앙취업지원센터"),
    ("univ",   "교육부", r"지역성장 인재양성|지역혁신중심 대학지원|지자체-대학 협력기반"),
    # 취약계층
    ("vuln",   "법무부", r"^직업훈련|교도작업운영및직업훈련.*직업훈련$"),
    ("vuln",   "통일부", r"북한이탈주민 교육훈련"),
    ("vuln",   "보건복지부", r"중증장애인직업재활"),
    # 직업계고·특수 기술교육기관
    ("school", "중소벤처기업부", r"마이스터고|기술사관"),
    ("school", "농림축산식품부", r"한국농수산대학교"),
    ("school", "해양수산부", r"해사고등학교"),
    ("school", "산업통상부", r"한국산업기술대"),
    # 분야별 직무·기능인력
    ("sector", "중소벤처기업부", r"산학협력인력양성|계약학과|인력유입인프라|연수사업|연수원 건립"),
    ("sector", "농림축산식품부", r"농업·농촌교육훈련|영농아카데미|예비농업인"),
    ("sector", "농촌진흥청", r"농산업교육훈련|농업과학기술교육|농업기계안전교육|농업전문인력양성"),
    ("sector", "해양수산부", r"어업인교육훈련|해양수산연수원|해운물류전문인력|선원 인력 공급|해기사 일자리"),
    ("sector", "산림청", r"임업기능인"),
    ("sector", "국토교통부", r"건설기능인|건설기술인교육|타워크레인인력|버스운전인력|철도핵심인력|드론 조종인력|항공전문인력|국토공간정보 인력"),
    ("sector", "문화체육관광부", r"전문인력 양성|관광산업 인재"),
    ("sector", "지식재산처", r"지식재산 인력|지식재산 전문인력|지식재산 디지털 교육|국제지식재산연수원|민간인력양성"),
    ("sector", "기후에너지환경부", r"산업·일자리전환"),
    # 첨단·디지털
    ("adv",    "과학기술정보통신부", r"인재양성|인력양성|SW융합인력양성|인재키움|AI·SW 중심대학|AI스타펠로우십|AI혁신인재|AI 융합혁신|가상융합 콘텐츠 제작"),
    ("adv",    "산업통상부", r"인력양성|인재양성|아카데미"),
    ("adv",    "우주항공청", r"인재양성\(R&D\)|핵심인력양성"),
    ("adv",    None, r"인재양성\(R&D\)|전문인력양성\(R&D\)|인력양성\(R&D\)"),
]

# ── 사업 일부만 관련: (분류, 내역사업 정규식 또는 None=전체·혼합)
PARTIAL = {
    "B00392": ("train",  r"산업인자위"),
    "B08823": ("vuln",   r"새일센터"),
    "B02273": ("vuln",   r"직업교육훈련"),
    "B00455": ("vuln",   r"직업훈련"),
    "B00497": ("vuln",   r"직업능력평가"),
    "B00369": ("sector", r"건설기능인력"),
    "B01660": ("life",   r"평생교육"),
    "B04297": ("adv",    r"인력양성"),
    "B00946": ("adv",    r"인력양성"),
    "B07372": ("adv",    r"전문인력 양성"),
    "B08254": ("adv",    r"인력양성"),
    "B06487": ("sector", r"인재양성"),
    "B02950": ("sector", r"전문가훈련|인력양성"),
    "B06327": ("sector", r"전문인력"),
    "B01894": ("school", r"전문대학"),
    "B08307": ("sector", r"훈련비"),
}


def clean(o):
    if isinstance(o, dict):
        return {(int(k) if hasattr(k, "item") else k): clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean(v) for v in o]
    if hasattr(o, "item"):
        o = o.item()
    if isinstance(o, float) and o != o:
        return None
    return o


def main():
    prj = pd.read_csv(D / "projects.csv")
    bud = pd.read_csv(D / "budget.csv")
    ds = pd.read_csv(D / "desc_summary.csv").set_index("id")
    it = pd.read_csv(D / "desc_items.csv")
    it["내역사업"] = it["내역사업"].fillna("").astype(str)
    st = pd.read_csv(D / "settlement_unit.csv")
    pex = pd.read_csv(D / "perf_execution.csv")
    pind = pd.read_csv(D / "perf_project_indicators.csv")

    # ① 분류
    rows = []
    for p in prj.itertuples(index=False):
        name = f"{p.세부사업} {p.단위사업} {p.프로그램}"
        cat, share_re, rel = None, None, "직접"
        if p.id in PARTIAL:
            cat, share_re = PARTIAL[p.id]
            rel = "일부"
        elif p.부처 in EXCLUDE_MIN or EXCLUDE_RE.search(p.세부사업):
            continue
        else:
            for c, m, rx in RULES:
                if (m is None or m == p.부처) and re.search(rx, name if m else p.세부사업):
                    cat = c
                    break
        if cat:
            rows.append({"id": p.id, "cat": cat, "share_re": share_re, "rel": rel})
    sel = pd.DataFrame(rows).merge(prj, on="id")

    # ② 연도별 금액 (억원). '일부' 사업은 2027 정부안 내역사업 비중을 모든 연도에 적용(추정)
    piv = bud.pivot_table(index="id", columns=["연도", "기준"], values="금액_억원", aggfunc="sum")
    share, part_items = {}, {}
    for r in sel.itertuples():
        if isinstance(r.share_re, str):
            allx = it[it.id == r.id]
            x = allx[allx.수준 == 1].drop_duplicates("내역사업")
            if x.empty:
                x = allx[allx.수준 == 2]
            tot = x["정부안_2027_백만원"].fillna(0).sum()
            hit = x[x.내역사업.str.contains(r.share_re)]
            if hit.empty:  # 1수준에 없으면 2수준(세부 내역)에서 찾는다
                hit = allx[(allx.수준 == 2) & allx.내역사업.str.contains(r.share_re)]
            s = hit["정부안_2027_백만원"].fillna(0).sum() / tot if tot else 1.0
            share[r.id] = round(min(max(s, 0), 1), 4)
            part_items[r.id] = ", ".join(re.sub(r"\s+", " ", v).strip(" ･○·-ㆍ") for v in hit.내역사업[:4])
        else:
            share[r.id] = 1.0
    sel["share"] = sel.id.map(share)

    years = [2024, 2025, 2026, 2027]
    out = []
    for r in sel.itertuples():
        d = ds.loc[r.id] if r.id in ds.index else None
        amt = {}
        for y in years:
            for b in ["정부안", "국회확정"]:
                v = piv[(y, b)].get(r.id) if (y, b) in piv.columns else None
                amt[f"{y}{'g' if b == '정부안' else 'n'}"] = None if v is None or pd.isna(v) else round(float(v) * r.share, 2)
        g = lambda k: (None if d is None or pd.isna(d.get(k)) else str(d.get(k)))
        out.append({
            "id": r.id, "cat": r.cat, "rel": r.rel, "share": r.share, "partItems": part_items.get(r.id, ""),
            "min": r.부처, "acct": r.회계기금, "field": r.분야, "sect": r.부문, "prog": r.프로그램, "unit": r.단위사업, "name": r.세부사업,
            "amt": amt, "form": g("지원형태"), "subsidy": g("국고보조율"), "new": g("신규"),
            "ben": (g("수혜자") or "")[:160], "purpose": (g("사업목적") or "")[:260], "dept": " ".join(x for x in [g("실국"), g("과팀")] if x and x != "-"),
        })

    # ③ 결산(단위사업) — 선택된 세부사업이 속한 단위사업의 결산. 세부사업 결산은 성과보고서(perf_execution)
    units = sel[["부처", "프로그램", "단위사업"]].drop_duplicates()
    su = st.merge(units, on=["부처", "프로그램", "단위사업"])
    settle_unit = su.groupby("연도")[["예산현액_억원", "지출액_억원", "이월액_억원", "불용액_억원"]].sum().round(1).reset_index().to_dict("records")

    pe = pex[pex.id.isin(sel.id)].copy()
    pe = pe.drop_duplicates(["id", "연도"])
    pexec = {}
    for r in pe.itertuples():
        pexec.setdefault(r.id, {})[int(r.연도)] = {"cur": r.예산현액, "exp": r.결산, "rate": r.집행률}
    for o in out:
        o["exec"] = pexec.get(o["id"], {})

    # ④ 성과지표 (2025 실적)
    pi = pind[pind.id.isin(sel.id)].copy()
    ind = []
    for r in pi.itertuples():
        ind.append({"id": r.id, "name": r.세부사업, "ind": r.성과지표, "target": r.목표, "actual": r.실적,
                    "rate": None if pd.isna(r.달성률) else float(r.달성률)})

    # ⑤ 전체 예산 합계(비중 계산용)
    totals = {f"{y}{'g' if b == '정부안' else 'n'}": round(float(piv[(y, b)].sum()), 1) for y in years for b in ["정부안", "국회확정"]}

    data = {"cats": {k: {"label": v[0], "scope": v[1]} for k, v in CATS.items()}, "projects": out,
            "settleUnit": settle_unit, "indicators": ind, "totals": totals,
            "meta": json.load(open(D / "meta.json", encoding="utf-8"))}
    js = json.dumps(clean(data), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    (OUT / "data.json").write_text(js, encoding="utf-8")
    # 페이지에 데이터를 넣어 파일 하나로도 열리게 한다 (template.html → index.html)
    tpl = (OUT / "template.html").read_text(encoding="utf-8")
    (OUT / "index.html").write_text(tpl.replace("/*__DATA__*/null", js.replace("</", "<\\/")), encoding="utf-8")

    flat = pd.DataFrame([{**{k: v for k, v in o.items() if k not in ("amt", "exec")},
                          "분류": CATS[o["cat"]][0], "범위": CATS[o["cat"]][1],
                          **{f"{k[:4]}_{'정부안' if k[4] == 'g' else '국회확정'}_억원": v for k, v in o["amt"].items()}} for o in out])
    flat.to_csv(OUT / "tvet_projects.csv", index=False, encoding="utf-8-sig")
    print(f"{len(out)}개 사업", flat.groupby("분류")["2027_국회확정_억원"].agg(["count", "sum"]).round(1).to_string(), sep="\n")


if __name__ == "__main__":
    main()
