# 말끔 필터

말끔 앱(iOS Safari 콘텐츠 차단기)이 내려받는 규칙을 만드는 저장소입니다

## 하는 일

1. 매주 월요일 03:17(한국 시간)에 GitHub Actions가 아래 목록을 공식 주소에서 받습니다
   목록 머리말의 라이선스 줄이 확인해 둔 것과 다르면 멈춥니다
2. Safari에서 쓸 수 없는 규칙을 거르고, 차단기 세 개(광고·추적·방해 요소)로 나눠 합칩니다
3. AdGuard SafariConverterLib로 Safari 규칙(JSON)으로 바꿉니다
4. 규칙 수 상한(10만 개), 지난 공개본 대비 변화(15%), 큰 사이트 전체 차단, WebKit 컴파일을 검사합니다
5. 모두 통과하고 지난 공개본과 규칙이 달라졌을 때만 GitHub Pages에 아래 파일을 올립니다
   하나라도 걸리면 올리지 않고 지난 결과를 그대로 둡니다
   규칙이 지난 공개본과 같으면 "변경 없음"으로 끝내고 버전도 올리지 않습니다
   - `ads.json`, `privacy.json`, `annoyance.json`: Safari 규칙
   - `manifest.json`: 이름(말끔 필터), 버전, 규칙 수, 해시, 원본 목록 버전
   - `NOTICE.md`, `LICENSES/`: 출처와 라이선스
   - `source.zip`: 그날 쓴 원본 목록, 추가 목록, 설정, 스크립트 전부 (대응 소스)
6. 올린 파일은 `published` 브랜치에 커밋하고 `rules-<버전>` 태그(예: `rules-1.0.1`)를 붙여 보관합니다
   이미 있는 태그는 덮어쓰지 않고 작업을 실패로 끝냅니다

## 버전

말끔 필터는 `1.0.0`부터 시작하는 `X.Y.Z` 버전을 씁니다
앱은 버전 문자열이 달라지면 새로 내려받으므로, 규칙이 실제로 바뀐 때만 올립니다

- patch(기본): `1.0.0` → `1.0.1`, `1.0.9` → `1.0.10`
- minor: `1.0.5` → `1.1.0` (목록 구성이 크게 바뀌었을 때 직접 고름)
- 지난 버전은 공개된 `manifest.json`에서 읽습니다. 못 받으면 가장 높은 `rules-X.Y.Z` 태그를 쓰고, 둘 다 없으면 추측하지 않고 실패합니다
- 지난 버전이 옛 날짜 형식(예: `202612151619`)이면 `1.0.0`부터 시작합니다

## 직접 실행

```bash
gh workflow run rules.yml -f bump=patch   # 또는 -f bump=minor
```

첫 `1.0.0` 공개도 같은 명령입니다. 지난 버전이 옛 날짜 형식이라 자동으로 `1.0.0`이 됩니다
검사 중 규칙 수 급변으로 멈췄고 직접 확인했다면 `-f force=true`를 더합니다

## 목록

| 차단기 | 목록 | 결과 파일 라이선스 |
|---|---|---|
| 광고 | EasyList(GPL-3.0 이상), YousList(CC BY 4.0), List-KR(GPL-3.0), filterslists-KO(GPL-3.0), `custom/korea.txt`(GPL-3.0) | GPL-3.0-only |
| 추적 | EasyPrivacy(GPL-3.0 이상) | GPL-3.0-or-later |
| 방해 요소 | Fanboy's Annoyance List, easylist.to 배포본(GPL-3.0 이상) | GPL-3.0-or-later |

방해 요소 목록은 CC BY 3.0으로 표시된 secure.fanboy.co.nz 배포본이 아니라 EasyList 라이선스를 따르는 easylist.to 배포본을 씁니다

목록을 빼거나 넣을 때는 `sources.json`만 고칩니다

## 손으로 돌리기

```bash
git clone --depth 1 --branch v4.3.4 https://github.com/AdguardTeam/SafariConverterLib.git converter
(cd converter && swift build -c release --product ConverterTool)
python3 -I pipeline/build.py --converter converter/.build/release/ConverterTool --out dist --compile --previous-version none
```

`--previous-version`에는 지난 버전(`1.0.3`) 또는 처음이면 `none`을 적습니다 (환경변수 `MALKKEUM_PREVIOUS_VERSION`도 됩니다). 생략하면 공개된 manifest에서 읽습니다

## 파일

- `sources.json`: 목록 주소, 라이선스, 차단기 구성, 지킬 도메인, 검사 기준
- `pipeline/build.py`: 받기부터 검사까지 전체 과정
- `custom/korea.txt`: List-KR·filterslists-KO에서 골라 낸 한국 광고 도메인 (GPL-3.0)
- `custom/exceptions.txt`: 한국 사이트가 깨질 때 지우거나 풀어 줄 규칙
- `tools/`: 분석용 도구 (`compile_check.swift`는 파이프라인도 씀)
- `PLAN.md`: 목록 선택 이유와 분석 결과

## 라이선스

변환 스크립트는 GPL-3.0으로 공개합니다.

`source.zip`과 `upstream/`에 든 원본 목록은 이 저장소의 라이선스가 아니라 각 목록의 원래 라이선스를 그대로 따릅니다 (예: YousList는 CC BY 4.0, EasyList는 GPL-3.0 이상 또는 CC BY-SA 3.0 이상). 원본 파일의 머리말은 고치지 않습니다 결과 파일마다의 라이선스와 각 목록의 저작자 표기는 결과 폴더의 `NOTICE.md`에 있습니다

이 저장소와 결과물은 어떠한 보증도 없이 제공됩니다. 원래 목록의 작성자는 말끔과 관계가 없습니다
