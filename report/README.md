# report/

Milestone별 제출물. 폴더 이름 앞 4자리는 마감일(MMDD).

```
report/
├── 1009_proposal/            10/9 Gradescope: 팀 + 논문 + 2~3문장 설명
│   └── proposal.md           제출 원문 그대로
├── 1030_checkin/             10/30 TA 체크인: 1페이지 요약, 핵심 주장, 주요 실험, 대안 가설 초안, 코드 상태
│   ├── working/              초기 상세 작업본과 결과표 생성 스크립트 (참고용)
│   │   ├── checkin_{en,ko}.pdf
│   │   └── make_tables.py
│   ├── checkin_{en,ko}_v1030.pdf         10/30에 가져갈 간결한 1페이지 고정본
│   └── overleaf_v1030.zip    Overleaf 업로드용: submit_v1030 + proposal + latexmkrc(XeLaTeX), 평평한 구조
├── 1120_draft/               11/20 보고서 리뷰: 4페이지 전체 초안 (재현 + H1 실험 결과 + H2 논의)
│   ├── draft_en_v1120.pdf       11/20 제출용 영문 4페이지 최종본 (표 3개 + H1 그래프 포함)
│   ├── draft_ko_v1120.pdf    국문 4페이지 참고본 (팀 검토용)
│   ├── report_{en,ko}_v1120.pdf  draft 수정본: positive control, rarity 검증, 출처 확인 반영 (변경 내역은 PR 참고)
│   ├── make_figures.py       결과 파일에서 그림(fig_*.pdf/png)과 부록 표를 생성 (make report)
│   └── fig_{h1,exposure}.{pdf,png}  보고서 그림
└── 1217_final/               12/17 최종 보고서
    ├── report_en_v1217.pdf    영문 제출본
    ├── report_ko_v1217.pdf    국문 참고본
    ├── overleaf_v1217.zip    XeLaTeX 원본, 부록 표, 그림을 포함한 업로드용 묶음
    └── main.tex, main_ko.tex, tab_*.tex  편집 가능한 XeLaTeX 소스
```

Overleaf는 `\input`을 프로젝트 루트 기준으로 찾으므로 zip 안은 하위 폴더 없이 평평하게 둔다.

| 마감 | 내용 | 폴더 | 
|---|---|---|
| 10/9 | 팀과 논문 제출 | `1009_proposal/` | 
| 10/30 | 체크인 (TA 면담) | `1030_checkin/` | 
| 11/20 | 보고서 초안 리뷰 | `1120_draft/` | 
| ~12/17 | 최종 보고서 (4페이지 + 참고문헌 + 부록) | `1217_final/` |

최종 보고서를 다시 빌드하려면 `report/1217_final/`에서 `latexmk -xelatex main.tex main_ko.tex`를 실행한다. 빌드 결과는 `main.pdf`와 `main_ko.pdf`이다. 그림은 같은 저장소의 `1120_draft/`를 참조한다.

Overleaf에서는 `overleaf_v1217.zip`을 새 프로젝트로 업로드하고 컴파일러를 XeLaTeX로 선택한다. 영문은 `main.tex`, 국문은 `main_ko.tex`를 Main document로 설정한다.
