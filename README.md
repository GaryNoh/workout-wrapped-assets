# workout-wrapped-assets

Workout Wrapped 스킬과 배경 영상 저장소. 가민·스트라바·애플 건강·삼성 헬스 운동 기록으로 스포티파이 Wrapped 스타일의 연말 결산 인스타 릴스(1080×1920)를 만든다.

사용 가이드(노션): https://app.notion.com/p/4373a5f3167280f4b88eed3c9fdfcb4c

## Skill

- `workout-wrapped.zip` — Claude에 올리는 스킬 파일 (압축 풀지 말고 그대로 업로드)
  1. claude.ai/plugins → 추가 → 플러그인 업로드 → `workout-wrapped.zip`
  2. 새 대화에서 "운동 랩드 만들어줘"
  - 코드 실행 기능이 켜져 있어야 한다.
- `workout-wrapped/` — 스킬 원본 (SKILL.md, references, scripts, engine)

### English

- `workout-wrapped-en.zip` — the English skill (upload the zip as is)
  1. claude.ai → Plugins → Add → Upload plugin → `workout-wrapped-en.zip`
  2. In a new chat: "Make my workout wrapped"
  - Guide: https://app.notion.com/p/43a3a5f31672813db11cc289af0160a9
  - Code execution must be on.
- `workout-wrapped-en/` — source. Same scripts and engine as the Korean skill, run with `--lang en --units mi`. Distance is in miles and shown as laps around Manhattan.

## Backgrounds

Background loops used by the **Workout Wrapped** skill (Spotify Wrapped–style workout recap reels).

`bg/` holds six 9:16, 1080×1920, 8-second loops exported from [Wrapped Gradient Studio](https://wrapped-gradient-studio.elicoleman.chatgpt.site/) with the default controls (Grain 40%, Softness 45%, Rotation 0°, Warp 0%, Motion "Radiant reveal" 65%).

| file | pattern | palette |
|---|---|---|
| echo.mp4 | Echo | Ultraviolet |
| orbit.mp4 | Orbit | Ultraviolet |
| spectrum.mp4 | Spectrum | Prism |
| portal.mp4 | Portal | Afterglow |
| scatter.mp4 | Scatter | Ember |
| flow.mp4 | Flow | Acid |

The skill downloads them from `https://raw.githubusercontent.com/GaryNoh/workout-wrapped-assets/main/bg/<file>`.
