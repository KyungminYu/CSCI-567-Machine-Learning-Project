# report/

Milestone별 제출물. 폴더 이름 앞 4자리는 마감일(MMDD).

```
report/
├── 1009_proposal/            10/9 Gradescope: 팀 + 논문 + 2~3문장 설명
│   └── proposal.md           제출 원문 그대로
├── 1030_checkin/             10/30 TA 체크인: 1페이지 요약, 핵심 주장, 주요 실험, 대안 가설 초안, 코드 상태
│   ├── working/              초기 상세 작업본과 결과표 생성 스크립트 (참고용)
    │   ├── checkin_{en,ko}.pdf
    │   └── make_tables.py
│   ├── submit_v1030/         10/30에 가져갈 간결한 1페이지 고정본
│   │   └── checkin_{en,ko}_v1030.pdf
│   └── overleaf_v1030.zip    Overleaf 업로드용: submit_v1030 + proposal + latexmkrc(XeLaTeX), 평평한 구조
└── 1120_draft/               11/20 보고서 리뷰: 전체 초안, 실험 설계, 결과
    ├── report_{en,ko}_v1120.pdf  영문/국문 초안 (HTML 렌더링본; 최종 페이지 확인은 Overleaf 컴파일본으로)
    ├── overleaf_v1120.zip    Overleaf 업로드용: main.tex(영문), main_ko.tex(국문), 그림, 부록 표, latexmkrc(XeLaTeX)
    ├── make_figures.py       결과 파일에서 그림(fig_*.pdf/png)과 부록 표(tab_*.tex)를 생성 (make report)
    └── report_draft.md       초기 골격 (참고용)
```

Overleaf는 `\input`을 프로젝트 루트 기준으로 찾으므로 zip 안은 하위 폴더 없이 평평하게 둔다.

| 마감 | 내용 | 폴더 | 상태 |
|---|---|---|---|
| 10/9 | 팀과 논문 제출 | `1009_proposal/` | 제출 완료 |
| 10/30 | 체크인 (TA 면담) | `1030_checkin/submit_v1030/` | 영문/국문 PDF 및 Overleaf ZIP 완성 |
| 11/20 | 보고서 초안 리뷰 | `1120_draft/` | 영문/국문 초안 및 Overleaf ZIP 완성 |
| ~12/17 | 최종 보고서 (4페이지 + 참고문헌 + 부록) | `1217_final/` (예정) | |
