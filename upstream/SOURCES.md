# 상위 필터 목록 출처 기록

내려받은 날짜: 2026-12-15(UTC 기준 분석일) / 2026-12-16(기록일). 모두 공식 주소에서 curl 로 받은 일반 텍스트이며 실행하지 않았습니다.
"줄 수"는 `wc -l` 기준(주석 포함)입니다. `*.hdr` 파일은 내려받을 때 받은 HTTP 응답 머리글입니다.
SHA-256 앞 12자리는 파일 변조 여부를 나중에 대조하기 위한 값입니다.

| 파일 | 공식 주소 | 라이선스(파일 머리글 기준) | 버전 / 마지막 수정 | 줄 수 | SHA-256(앞 12자리) |
|---|---|---|---|---|---|
| easylist.txt | https://easylist.to/easylist/easylist.txt | `Licence: https://easylist.to/pages/licence.html` (GPL-3.0 이상 또는 CC BY-SA 3.0 이상 중 선택, 출처 표기 "The EasyList authors") | 202612151506 / 2026-12-15 15:06 UTC | 81,942 | def65c3dbca7 |
| easyprivacy.txt | https://easylist.to/easylist/easyprivacy.txt | 위와 동일 (같은 Licence 줄) | 202612151506 / 2026-12-15 15:06 UTC | 57,850 | fc751de18629 |
| fanboy-annoyance.txt | https://secure.fanboy.co.nz/fanboy-annoyance.txt | `License: http://creativecommons.org/licenses/by/3.0/` (CC BY 3.0) | 202612150400 / 2026-12-15 04:00 UTC | 56,685 | 84c09857fc5d |
| fanboy-cookiemonster.txt | https://secure.fanboy.co.nz/fanboy-cookiemonster.txt | `License: http://creativecommons.org/licenses/by/3.0/` (CC BY 3.0) | (버전 줄 없음) / 2026-12-12 22:35 UTC | 26,230 | 9af2722f221b |
| youslist.txt | https://raw.githubusercontent.com/yous/YousList/master/youslist.txt | `License: https://github.com/yous/YousList#license` (CC BY 4.0) | 20261201 | 7,836 | 71f91c02e0e8 |
| list-kr-adguard.txt | https://cdn.jsdelivr.net/npm/@list-kr/filterslists@latest/dist/filterslist-AdGuard.txt | `License: https://github.com/List-KR/List-KR/blob/master/LICENSE` (GPL-3.0) | (버전 줄 없음) / 2026-12-14T13:48:53Z | 4,584 | 3f11947c1a24 |
| list-kr-ubo.txt | https://cdn.jsdelivr.net/npm/@list-kr/filterslists@latest/dist/filterslist-uBlockOrigin.txt | 위와 동일 (GPL-3.0) | (버전 줄 없음) / 2026-12-15T13:59:41Z | 4,163 | ff55f51a02cc |
| filterslists-ko-classic.txt | https://cdn.jsdelivr.net/npm/@filteringdev/filterslists-ko@latest/dist/filterslist-AdGuard-classic.txt | `Licence: https://github.com/FilteringDev/filterslists-KO/blob/master/LICENSE` (GPL-3.0) | 2026.20802.1 | 5,085 | 998d73f2ab4c |
| adguard-base-safari-opt.txt | https://filters.adtidy.org/extension/safari/filters/2_optimized.txt | 머리글에 라이선스 줄 없음. AdguardFilters 저장소가 GPL-3.0 (비교용, 배포 대상 아님) | 2.5.11.75 / 2026-12-15T12:14:29+00:00 | 50,556 | 7fe044317455 |
| adguard-tracking-safari-opt.txt | https://filters.adtidy.org/extension/safari/filters/3_optimized.txt | 위와 동일 (비교용, 배포 대상 아님) | 2.1.17.98 / (HTTP Last-Modified 2026-12-15 13:00 GMT) | 125,257 | 7df208b95c2b |

## 메모

1. Fanboy Annoyance 는 EasyList Cookie(fanboy-cookiemonster)를 이미 포함합니다. 쿠키 목록의 규칙 25,433개 중 25,390개(99.8%)가 Annoyance 에 같은 글자로 들어 있습니다. 그래서 쿠키 목록은 따로 쓰지 않습니다(비교용으로만 보관).
2. List-KR 은 uBlock Origin 변형도 받았으나 변환에는 AdGuard 변형을 씁니다. 이유는 `!#if adguard_app_ios` 같은 Safari 전용 조건 구간이 있어 AdGuard 문법 기준으로 필요한 줄만 고를 수 있기 때문입니다.
3. 두 한국어 목록과 AdGuard 최적화판은 머리글에 `Version` 줄이 없거나 날짜가 시각 형태입니다. 정확한 시점은 위 SHA-256 으로 구분합니다.
4. Peter Lowe 목록과 비상업용(NC) 라이선스 목록은 받지 않았습니다.
5. 대용량 변환 결과(JSON)는 이 폴더에 저장하지 않았습니다(작업용 임시 폴더에서만 생성).
