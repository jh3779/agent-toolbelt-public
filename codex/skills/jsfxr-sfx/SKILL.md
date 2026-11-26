---
name: jsfxr-sfx
description: "Use when a game or small web project needs quick 8-bit / retro sound effects (coin pickup, jump, hit, laser, explosion, UI blip, click) made in code or by hand: picks a jsfxr preset, keeps the exact sound as a saved JSON so it is reproducible, renders WAV files, and wires playback into the project. Wraps the external library jsfxr (chr15m/jsfxr, npm 'jsfxr', site sfxr.me, Unlicense). Not for realistic or cinematic sound. Asks before adding the dependency. Triggers: 효과음 만들어줘, 게임 효과음, 8비트 효과음, 레트로 효과음, 동전 소리, 점프 소리, 피격 소리, 버튼 클릭음, jsfxr, sfxr, chiptune sfx."
metadata:
  origin: Claude 판(skills/jsfxr-sfx)에서 2026-11-10 이식 — 본문 동일(Claude 전용 경로 없음). Codex에서 실행해 본 적 없음. 원래 출처: self-written (2026-11-10) from the user's pasted jsfxr guide, checked against the upstream README, index.html (site UI labels), package.json and the sfxr.js source of npm jsfxr 1.4.1. Own wording, no upstream code copied.
  status: v1 - guidance only. The library was installed in a scratch folder and READ, not executed (the run was blocked), so every API and CLI behaviour below comes from the source, not from a run.
---

> 이 스킬은 외부 라이브러리 jsfxr를 쓰는 안내서이며 포함된 스크립트는 없다. `$SKILL_DIR` 경로는 필요하지 않다.

# jsfxr-sfx — 8비트 효과음을 코드로 만들고 재현 가능하게 보관

jsfxr는 고전 sfxr(Dr. Petter)의 JavaScript 포트다. 버튼 한 번으로 **레트로풍 짧은 효과음**(동전·점프·피격·레이저·폭발·UI 소리)을 만든다. 사실적이거나 영화 같은 소리는 만들지 못한다.

- 라이브러리: `chr15m/jsfxr`, npm `jsfxr`(확인 시 1.4.1, 2026-05-05 게시), 사이트 `https://sfxr.me`. 라이선스는 **Unlicense**(퍼블릭 도메인).
- 이 스킬은 길잡이다. 라이브러리 코드를 복사하지 않고, 쓰는 순서와 함정만 적는다.

## 원칙

1. **마음에 든 소리는 JSON으로 저장한다.** `sfxr.generate("pickupCoin")`는 **호출할 때마다 다른 소리**를 만든다(소스 확인: 프리셋 함수가 매번 무작위 값을 뽑음). 코드에 프리셋 이름만 두면 실행마다 소리가 달라진다. 고른 소리의 정의(JSON 또는 짧은 base58 문자열)를 프로젝트에 파일로 두고 거기서 렌더한다.
2. **의존성 추가는 먼저 묻는다.** `npm i jsfxr`는 사용자 프로젝트의 `package.json`을 바꾼다. 사용자가 요청한 프로젝트에서만, 확인 후 설치한다. 이 스킬이 임의로 설치하지 않는다.
3. **소리의 성격을 먼저 알린다.** 8비트 합성음이라는 점, 그리고 "이 소리가 어울리는지"는 사용자가 들어 보고 정한다(에이전트는 듣지 못한다 → 측정은 `earshot-audio`, 아래).

## 길 3가지

### A. 사이트에서 사람이 고른다 (설치·가입 없음)
`https://sfxr.me`에서 프리셋 버튼(Pickup/coin, Explosion, Jump 등)을 누르면 새 소리가 나오고, `Mutate`로 조금씩 바꾼다. 소스에서 확인한 저장 방법: **`Download:` 아래 `*.wav` 링크**로 WAV, **`Save As:` 아래 `*.json` 링크**로 소리 정의. 에이전트는 사이트를 조작하지 않는다. 사용자가 고른 JSON·WAV 파일 경로를 받아 이후를 맡는다.

### B. 코드에서 만든다 (프로젝트에 라이브러리 추가)
```js
import { sfxr } from "jsfxr";          // CommonJS: const sfxr = require("jsfxr").sfxr;
const def = sfxr.generate("pickupCoin"); // 프리셋: pickupCoin laserShoot explosion powerUp hitHurt jump blipSelect synth tone click random
// 옵션: sfxr.generate("jump", { sound_vol: 0.25, sample_rate: 44100, sample_size: 8 })  (이 값이 기본값)
```
- `generate`가 돌려주는 것이 소리 정의다. 이것을 JSON으로 저장한다(원칙 1).
- 저장한 정의에서 재생·변환: `sfxr.toWave(def)`(WAV 객체, `.dataURI` 포함), `sfxr.toBuffer(def)`(샘플 배열), `sfxr.toAudio(def)` / `sfxr.play(def)`(브라우저 재생), `sfxr.b58encode(def)` ↔ `sfxr.b58decode(str)`(짧은 문자열 ↔ JSON). 문자열은 `sfxr.toAudio("<base58>")`에 바로 줄 수도 있다.
- 약간 변형하려면 낮은 수준 `Params`의 `mutate()`가 있다(README가 안내). 변형 후에도 결과를 JSON으로 다시 저장한다.
- **재생은 브라우저용**이다. 브라우저의 소리 정책상 첫 소리는 사용자 동작(클릭 등) 뒤에 나야 한다. Node에서 파일을 만들 때는 재생이 아니라 `toWave(def).dataURI`의 base64를 디코드해 `.wav`로 쓴다.

### C. 브라우저 없이 WAV로 내보낸다
- 패키지에 **CLI `sfxr-to-wav`**가 들어 있다(저장소·npm 모두 확인). 소스상 사용법: 소리 정의를 base58 문자열(사이트 공유 URL의 그것)로 인자에 주거나, **JSON을 표준입력으로 파이프**하고 출력 파일명(`*.wav`)을 인자로 준다.
  ```bash
  cat assets/sfx/coin.sfxr.json | npx sfxr-to-wav assets/sfx/coin.wav
  ```
- 기본 출력은 샘플 크기 8비트·44.1 kHz, 볼륨 0.25다. 입력 JSON의 `sample_rate`·`sample_size`·`sound_vol`이 우선하는지는 실행해 보지 못했다. 결과 파일을 `measure`로 확인한다.

## 보관 규칙
- 소리 정의: `assets/sfx/<이름>.sfxr.json`(프로젝트의 기존 에셋 폴더가 있으면 거기). 렌더한 WAV는 필요할 때만 둔다.
- 코드는 **정의 파일에서 읽어** 재생한다. 프리셋 이름으로 매번 새로 만들지 않는다.
- 이름은 용도로 짓는다(`coin`, `jump`, `hit`, `ui-click`). 어떤 프리셋에서 시작했는지는 파일 옆 README나 주석에 한 줄만 적는다.

## 함정
- **README의 예제 JSON은 그대로 복사하면 안 된다.** `p_base_freq` 값에 `<F2>`라는 글자가 섞여 있다(`0.2612<F2>6191208337196`). 사이트에서 저장한 JSON이나 `generate`로 만든 정의를 쓴다.
- 짧은 시간에 같은 소리를 여러 번 재생하면 겹친다. 연타 UI(클릭음)는 재생 간격이나 중복 재생 정책을 정한다.
- 볼륨 기본값 0.25는 작은 편이다. 게임 음악·다른 효과음과 레벨을 맞춰야 하면 `sound_vol`을 조정하거나 재생 쪽 gain으로 맞춘다.
- 8비트 해상도는 **의도된 질감**이다. 깨끗한 음질이 목적이면 이 도구가 아니다.

## 확인 (측정은 earshot-audio)
소리가 의도한 길이·크기인지, 터짐(클리핑)이 없는지는 귀 대신 측정한다. earshot이 설치되어 있으면(`earshot-audio` 스킬이 설치 상태를 점검한다):
- `earshot measure <wav>` — 길이, LUFS, 피크, 클리핑 같은 순수 측정(모델 없이 빠름).
- `earshot describe <wav>` — 어떤 소리로 읽히는지. 8비트 합성음은 `realness`가 **합성**으로 읽는 것이 정상이다. 결함으로 보고하지 않는다.
- 취향(어울리는지)은 측정으로 판단되지 않는다. 사용자가 들어 보고 정한다.

## 하지 않는 것
- 사용자 프로젝트에 승인 없이 `npm i`를 하는 것, 사이트 조작이나 유료 Pro 버전 기능 안내를 대신하는 것.
- 프리셋 이름만으로 소리를 고정했다고 말하는 것(원칙 1).
- 들어 보지 않고 "소리가 좋다"고 말하는 것.
- 업스트림 코드·문서를 이 저장소로 복사하는 것.

## 한계
- 이 스킬의 API·CLI 설명은 **소스를 읽어 확인한 것이고 실행해 본 것이 아니다.** 특히 CLI 입력 JSON과 기본 출력 설정의 관계, Node에서의 `toWave` 사용은 직접 돌려 보지 못했다. 쓰는 프로젝트에서 첫 소리를 만들 때 결과 WAV를 `measure`로 한 번 확인한다.
- 사이트의 버튼 이름은 소스 기준이라 사이트 개편 시 달라질 수 있다.
- 생성된 소리에 대한 별도 라이선스 조항은 저장소에서 확인하지 못했다(라이브러리는 Unlicense).
