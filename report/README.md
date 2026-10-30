# report/

Milestone별 제출물. 폴더 이름 앞 4자리는 마감일(MMDD).

```
report/
├── 1009_proposal/            10/9 Gradescope: 팀 + 논문 + 2~3문장 설명
│   └── proposal.md           제출 원문 그대로
├── 1030_checkin/             10/30 TA 체크인: 1페이지 요약, 핵심 주장, 주요 실험, 대안 가설 초안, 코드 상태
│   ├── working/              초기 상세 작업본과 결과표 생성 스크립트 (참고용)
    │   ├── checkin_{en,ko}.tex / .pdf
    │   ├── make_tables.py
    │   └── tab_repro.tex, tab_blind.tex
│   ├── submit_v1030/         10/30에 가져갈 간결한 1페이지 고정본
│   │   └── checkin_{en,ko}_v1030.pdf
│   └── overleaf_v1030.zip    Overleaf 업로드용: submit_v1030 + proposal + latexmkrc(XeLaTeX), 평평한 구조
└── 1120_draft/               11/20 보고서 리뷰: 전체 초안, 실험 설계, 예비 결과
    └── report_draft.md       TA 피드백 이후 채울 보고서 골격 (현재 TBD만 작성)
```

최종 체크인 TeX 원본은 `docs/1030_checkin/checkin_{en,ko}_v1030.tex`에 있다.
원격 저장소의 초기 Overleaf import 파일은 이력 보존을 위해 `docs/1030_checkin/legacy/`에 정리했다.

Overleaf는 `\input`을 프로젝트 루트 기준으로 찾으므로 zip 안은 하위 폴더 없이 평평하게 둔다.

| 마감 | 내용 | 폴더 | 상태 |
|---|---|---|---|
| 10/9 | 팀과 논문 제출 | `1009_proposal/` | 제출 완료 |
| 10/30 | 체크인 (TA 면담) | `1030_checkin/submit_v1030/` | 영문/국문 PDF 및 Overleaf ZIP 완성 |
| 11/20 | 보고서 초안 리뷰 | `1120_draft/` | TA 피드백 이후 작성할 골격만 준비 |
| ~12/17 | 최종 보고서 (4페이지 + 참고문헌 + 부록) | `1217_final/` (예정) | |

## 빌드

```bash
python report/1030_checkin/working/make_tables.py        # 표 갱신 (작업본만)
cd docs/1030_checkin && latexmk -xelatex checkin_en_v1030.tex checkin_ko_v1030.tex
```

국문판은 XeLaTeX 필요 (Overleaf: Menu > Compiler > XeLaTeX).
