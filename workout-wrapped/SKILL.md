---
name: workout-wrapped
description: 가민·스트라바 운동 기록으로 스포티파이 Wrapped 스타일의 연말 결산 인스타 릴스(1080×1920, 약 35초)를 만든다. "운동 랩드", "운동 연말결산 영상", "workout wrapped"를 만들어 달라고 할 때 쓴다.
---

# Workout Wrapped

운동 기록 → 지표 계산 → 문구 → 영상까지 만든다. 디자인(폰트, 크기, 색, 배경, 컷 길이)은 엔진에 고정돼 있고, 사람마다 바뀌는 건 데이터와 문구뿐이다. 사용자와는 한국어로, 짧고 친근하게 이야기한다.

## 흐름 (순서대로, 질문은 단계마다 한 번에 모아서)

### 1. 데이터 소스 묻기
"어떤 앱에 운동 기록이 있어요?" 선택지는 아래 문구 그대로 쓴다 (선택형 질문 도구가 있으면 그것으로).

| 선택지 | 설명 |
|---|---|
| 가민 | 자동 수집과 파일 업로드 중에 고를 수 있어요. |
| 스트라바 | 자동 수집과 파일 업로드 중에 고를 수 있어요. |
| 애플 건강 앱 | 사용자가 직접 앱에 들어가서 운동 기록을 export 해야해요 |
| 삼성 헬스 앱 | 사용자가 직접 앱에 들어가서 운동 기록을 export 해야해요 |

- 가민·스트라바를 고르면 Chrome을 열기 전에 반드시 한 번 더 묻는다 (선택형 질문 도구가 있으면 그것으로). Chrome 연결 여부와 상관없이 사용자의 선택을 먼저 받는다.
  - 질문: "Claude가 자동으로 수집할까요? 직접 업로드하실 건가요?"
  - 선택지 (문구 그대로, [서비스]는 가민 또는 스트라바):

    | 선택지 | 설명 |
    |---|---|
    | 자동 수집 | Claude가 Chrome에서 [서비스] 기록을 가져와요 |
    | [서비스]에서 export하여 직접 업로드 | [서비스]에서 기록 파일을 내보내 대화에 올려요 |

  - 자동 수집을 고르면: Claude in Chrome 도구가 이 세션에 있으면 바로 `references/collect.md` A로 수집한다. 없으면 `references/collect.md` B의 "Chrome 미연결 안내문"을 그대로 보내고, 이어서 해당 서비스의 업로드 안내문을 보낸다. 사용자가 확장을 설치하고 "다시 해줘"라고 하면 A로 다시 시도한다.
  - 직접 업로드를 고르면: 애플·삼성과 같이 추가 질문 없이 `references/collect.md` B의 해당 서비스 안내문을 그대로 보낸다.
  - 자동 수집 중에도 사용자가 "파일로 할게요"라고 하면 멈추고 B 안내문으로 간다.
- 애플·삼성을 고르면: 스트라바 연동 여부 등 추가 질문 없이 바로 `references/collect.md` B의 해당 안내문을 그대로 보낸다.

### 2. 수집과 정리
`references/collect.md` 를 그대로 따른다.
- 기본: Claude in Chrome 으로 사용자가 직접 로그인한 탭에서 `scripts/collect_*.js` 실행 (읽기 전용).
- 예비: CSV / 데이터 내보내기 파일 업로드.
- 결과: `python3 scripts/normalize.py ... -o activities.csv` → `activities.csv.report.json` 검사 (기간 누락, 이상 기록, 처음 보는 종목). 재시도는 두 번까지, 그다음은 선택지를 준다.

### 3. 지표 계산
`python3 scripts/analyze.py activities.csv -o metrics.json`
- 성장 지표는 기간 앞 1/4과 뒤 1/4 각각의 최고 기록끼리 비교한다 (쉬엄쉬엄 한 날에 흔들리지 않게). 개선된 게 없으면 성장 파트는 빠진다.
- 추가 스토리 후보(candidates)는 데이터에서 성립하는 것만 나온다.
- Top 3 에는 3회 이상 한 종목만 들어간다. 해당 종목이 없으면 운동 시간이 가장 많은 종목 1개만 보여준다 (1종목이면 순위 숫자와 "운동 시간 기준"이 빠진다).
- `warnings` 에 `few_records` 가 있으면(기록 5개 미만) 렌더링 전에 알린다: "기록이 N번뿐이라 영상이 짧고 단순하게 나올 수 있어요. 그래도 만들까요?"
- analyze 가 `NO_ROWS` 로 멈추면 영상을 만들지 않고, 기간이나 데이터 소스를 다시 확인해 달라고 한다.

### 4. 지표 공유 + 사진 요청 (사용자 확인 단계)
영상 씬 순서대로 들어갈 숫자를 보여준다: 기간·데이터 소스, 운동한 날·세션, 성장(어떤 기록끼리 비교했는지 날짜 포함), 총 운동 시간, 총 거리(비유), Top 3 종목의 시간·횟수·거리. 틀린 게 있으면 고친다.
이어서:
- 추가 스토리 후보를 보여주고 최대 2개 고르게 한다. 고른 장면은 고정 스토리가 끝난 뒤, Top 3와 Goodbye 사이에 고른 순서대로 들어간다. 넣으면 영상이 몇 초가 되는지 함께 말한다.
- "올해 집중한 운동은 1위 ○○, 2위 ○○, 3위 ○○예요. 종목별로 사진을 1장씩 올려주면 영상에 넣어드려요. (선택) 정사각형으로 잘라 쓰니 인물이 가운데 있는 사진이 좋아요."

### 5. 문구
`references/copy.md` 규칙으로 `copy.json` 을 쓴다. 숫자는 metrics.json 값만 쓴다.

### 6. 영상 만들기
```
bash scripts/setup_engine.sh ./ww-work          # 처음 한 번: 엔진 복사, npm 설치, 배경 영상 받기, 브라우저 찾기
python3 scripts/build_wrapped.py metrics.json copy.json -o wrapped.json --photos-dir <사진 폴더> --public ./ww-work/engine/public
bash scripts/render.sh ./ww-work/engine wrapped.json --still 1 check.png <BROWSER>   # 먼저 한 장 확인
bash scripts/render.sh ./ww-work/engine wrapped.json Workout_Wrapped_<연도>.mp4 <BROWSER>
```
- 렌더링은 5~10분 걸린다. 시작 전에 사용자에게 알린다.
- 스킬 폴더 안의 engine 은 원본이다. 항상 작업 폴더로 복사해서 쓴다 (setup_engine.sh 가 한다).
- setup 이 `BG_DOWNLOAD_FAILED` 나 `BROWSER_ENSURE_FAILED` 를 내면, 이 환경에서는 렌더링이 어렵다고 사실대로 말하고 wrapped.json 과 지표 요약까지만 전달한다.

### 7. 전달
영상 파일을 보내고 한두 줄로 마무리한다: 음악은 인스타 편집 화면에서 넣으면 된다는 것 (추천: Mac Miller – Dang!, Jungle – Back On 74).

## 지키는 것
- 로그인·비밀번호·인증 코드는 사용자가 직접 한다. Claude 는 기록을 읽기만 한다.
- 운동 기록은 이 대화 안에서만 쓰고 다른 곳으로 보내지 않는다.
- 문구에서 작은 숫자를 놀리거나 남과 비교하지 않는다.
