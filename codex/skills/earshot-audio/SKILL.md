---
name: earshot-audio
description: "Use when you must judge, choose, trim, verify or compare sound you cannot hear: picking a sound effect from candidates, finding the clean moment in a recording, checking whether a clip is a real recording or code-synthesized, reviewing a video's audio (events over time, sync to picture, loudness), A/B-ing a mix change, or giving a code-made film its effects from a sound bank. Routes to the external open-source tool earshot (Leonxlnx/earshot, MIT, runs locally on CPU, CLI + MCP) and states what it can and cannot judge. Checks setup first and never installs or downloads without the user's yes. Triggers: 소리 검토, 효과음 골라줘, 효과음 넣어줘, 오디오 분석, 영상 소리 확인, 싱크 확인, 믹스 비교, 소리 직접 들어보고, earshot, audio review, sound effect pick, sync to picture."
metadata:
  origin: Claude 판(skills/earshot-audio)에서 2026-11-08 이식 — MCP 등록 명령 등 Codex용으로 개작, 나머지 본문 동일. Codex에서 실행해 본 적 없음. 원래 출처: self-written (2026-11-08) from the user's pasted earshot guide, checked against the upstream README, skills/earshot/SKILL.md and docs/LIMITS.md (v0.4.1). Own wording, no upstream text or code copied; the upstream skill stays the detailed reference.
  status: v1 - routing and guardrails only. Not run against a real earshot install; command forms come from upstream docs and `codex mcp add --help`.
---

> 이 스킬은 외부 도구 earshot을 쓰는 안내서이며 포함된 스크립트는 없다. `$SKILL_DIR` 경로는 필요하지 않다.

# earshot-audio — 소리를 "들어 보고" 판단하게 하는 길잡이

에이전트는 소리를 듣지 못한다. 이 스킬은 **소리에 대해 말하기 전에 측정값을 먼저 얻게** 하고, 그 도구인 earshot(외부 오픈소스, 로컬 CPU 실행)로 가는 길과 한계를 적어 둔다. earshot 자체를 대체하거나 복제하지 않는다. 상세 명령 목록과 숫자 읽는 법은 업스트림의 `skills/earshot/SKILL.md`와 `docs/LIMITS.md`가 원본이다.

- 출처: `https://github.com/Leonxlnx/earshot` (MIT, 2026-11-08 확인 시 v0.4.1, 2026-10-15 공개).
- 업스트림 스킬(`skills/earshot`)을 `~/.codex/skills/` 등 스킬 폴더에 따로 복사해 둘 수도 있다. 그건 사용자가 선택할 일이고, 이 스킬은 그것 없이도 동작한다.

## 원칙

1. **측정 없이 소리를 묘사하지 않는다.** "이 효과음이 어울린다", "싱크가 맞다"를 earshot 결과 없이 말하지 않고, 보고할 때 숫자를 함께 인용한다(예: `strong match, z +3.9`, `-14.2 LUFS`, `싱크 오프셋 -12 ms`).
2. **취향·감정은 판단하지 않는다.** 아름다운지, 이야기에 맞는지는 사용자가 정한다. 근거와 후보만 준다.
3. **설치·다운로드·설정 변경은 사용자의 확인 후에만 한다.** 아래 "설치" 참고.
4. **오디오를 밖으로 보내지 않는다.** earshot은 기본적으로 로컬에서 돈다. `llm` 명령(Gemini)은 사용자가 자기 키를 설정했고 **업로드에 명시적으로 동의했을 때만** 쓰고, `--yes-upload`를 스스로 붙이지 않는다.
5. **라이선스·출처는 소리로 알 수 없다.** earshot은 파일의 사용 허가 여부를 판단하지 못한다.

## 먼저 설치 상태를 본다 (읽기만)

```bash
which uv ffmpeg ffprobe earshot
codex mcp list | grep -i earshot
earshot doctor          # 설치돼 있을 때: 패키지·ffmpeg·모델 캐시 상태 (모델을 새로 받지 않는다)
```

- `earshot`이 없으면 **사용자에게 아래 설치를 제안**하고 멈춘다. 임의로 설치하지 않는다.
- 있으면 바로 쓴다. MCP가 등록돼 있으면 CLI보다 MCP를 쓴다(아래 비용 참고).

## 설치 (사용자가 yes라고 한 뒤에만)

사전 조건: `uv`와 `ffmpeg`/`ffprobe`가 PATH에 있어야 한다. 사용자에게 먼저 알릴 것:

- **처음 모델 사용 시 약 1.1 GB를 내려받는다**(CLAP과 AudioSet 태거, 각각 고정 리비전의 safetensors). 이후에는 캐시에서만 읽고 네트워크에 접속하지 않는다.
- earshot 자체는 무료지만 Codex 사용량은 따로 든다.
- 아래 세 번째 명령은 Codex의 MCP 설정(`~/.codex/config.toml`)을 바꾼다.

```bash
uv tool install "earshot[mcp] @ git+https://github.com/Leonxlnx/earshot"
earshot doctor --fetch                                              # 모델을 지금 받는다 (~1.1 GB)
codex mcp add earshot --env EARSHOT_THREADS=3 -- earshot mcp
```

- 업데이트: `uv tool upgrade earshot`. 느린 기기에서 MCP 도구가 안 뜨면 모델 로딩 시간 때문일 수 있다(`earshot mcp --warm`은 시작 시 모델을 미리 올린다).
- `earshot llm`(선택, Gemini)을 쓰려면 `"earshot[mcp,llm] @ git+..."`로 설치하고 키는 환경변수 `GEMINI_API_KEY`로만 준다. 키를 파일에 쓰지 않는다.

## 무엇을 묻느냐 → 무엇을 쓰나

| 하려는 일 | 명령 (MCP 도구 이름은 같음) |
|---|---|
| 후보 폴더에서 설명에 맞는 소리 고르기 | `earshot rank "<소리 설명>" <폴더> --top 5` |
| 긴 녹음에서 깨끗한 순간 찾기(샘플 트림) | `earshot find <파일> "<소리 설명>" --top 3` |
| 이 소리가 어떤 소리인지 말로 | `earshot describe <파일> [--start --end]` |
| 설명이 이 소리에 맞는지 한 건 확인 | `earshot match <파일> "<설명>" --alts "<헷갈릴 만한 소리>" ...` |
| 실제 녹음인가, 코드로 만든 소리인가 | `earshot realness <파일> [--start --end]` |
| 영상의 소리를 시간순으로(사건·구간·싱크·음량) | `earshot timeline <영상> [--cues cues.json]` |
| 위 결과를 이미지로(프레임·스펙트로그램·마커) | `earshot sheet <영상> -o sheet.png` 후 PNG를 직접 연다 |
| 런치 영상 기준 점수표와 수정 순서 | `earshot critique <영상>` |
| 믹스 변경 전후 비교 | `earshot ab before.wav after.wav --query "<설명>"` |
| 음량·트루피크 등 순수 측정 | `earshot measure <파일>` (모델 없이 빠름) |
| 코드로 만든 영상에 효과음 입히기 | `earshot kit init --preset calm|crisp|minimal|launch` → `kit render` → `kit check`, 후보는 `earshot sfx list` |

- **경로는 절대경로로** 넘긴다. `--json`이면 전체 결과, 기본 출력은 요약부터 나온다.
- 소리 설명은 **용도가 아니라 소리 자체**("두꺼운 나무문이 작은 방에서 쾅 닫히는 소리"; "로고용 소리"는 들리지 않는다). 헷갈릴 만한 대안을 `--alts`로 같이 준다. 경계값이면 표현을 두세 가지로 바꿔 보고 일관된 쪽을 믿는다.
- **한 번에 하나씩 바꾸고** 바꾼 뒤 다시 측정한다. 짧은 소리는 통째 파일이 아니라 `find`로 자른 구간에 `describe`·`realness`를 건다.

## 비용

- CLI는 호출마다 새 프로세스라 **모델을 매번 올린다(약 20~40초)**. `measure`, `sfx`, `kit`는 모델을 쓰지 않는다.
- 호출이 몇 번을 넘으면 MCP(모델이 계속 떠 있음) 또는 한 개의 파이썬 스크립트(`from earshot import api`)로 처리한다.
- 60~90초 영상의 `timeline`은 노트북 CPU에서 약 1.5분이 걸린다고 업스트림이 밝힌다.

## 결과 읽기 (요지)

- **정확한 값**: LUFS, dBTP, LRA, 시간(ms), 대역. 레벨 판단은 이것으로 한다.
- **`z`**(match·rank·find·describe): 3 이상 strong, 2.5~3 plausible, 2~2.5 weak, 2 미만 no match. 코사인 값을 확률처럼 말하지 않는다.
- **`p_real`**: 실제 vs 코드 합성의 증거일 뿐 증명이 아니다. 근거 목록을 읽고, 쓸 구간 자체에 건다. `uncertain`은 "설계된 소리" 정도로 읽는다.
- **싱크**: 오프셋은 소리 − 화면(음수면 먼저 들림). `chance`(무작위 편집이 받는 점수)보다 충분히 높을 때만 의미가 있다.
- 상세 기준표는 업스트림 `skills/earshot/SKILL.md`의 "Reading the numbers".

## 한계 (필요한 때 그대로 말한다)

- 취향·감정·브랜드 적합성, 말의 내용(음성 인식 없음), 가사·언어 판단은 못 한다.
- 시끄러운 믹스 속 사건의 **라벨은 추측**이다(노출된 소리는 절반 정도, 음악 밑은 4분의 1 정도 맞는다고 업스트림이 밝힘). 시간과 음량은 믿을 만하다. 음악 장르·무드는 힌트일 뿐이다.
- 모델은 14 kHz(태거는 8 kHz) 위를 못 듣는다. 공기감·저역 차단은 `measure`로 본다.
- 런치 점수표의 기준 범위는 저자가 고른 7편의 영상(SaaS·AI 런치 스타일)에서 나왔다. 조용한 단편이나 피아노곡에는 안 맞는 규칙이 있다.
- `forge`(코드로 소리 만들기)는 earshot 자신의 모델을 최적화하므로 모델 점수가 올라도 소리가 좋아졌다는 뜻이 아니다(Goodhart). 측정값(대역 균형·꼬리)과 사람의 귀로 확인한다. 이 스킬은 forge 절차를 다루지 않는다.

## 소리 은행(`sfx`/`kit`)을 쓸 때의 주의

- 은행의 소리는 **코드로 합성한 것**(15개는 CC0 녹음을 코드로 근사)이지 녹음이 아니다. 녹음된 소리가 필요하면 업스트림의 `real-sound` 스킬 쪽이다.
- **상업적 이용 범위는 업스트림에서도 미정**이다: 2026-11-08 기준 "렌더된 은행 소리의 라이선스(영상 상업 사용)" 이슈(#21)가 열려 있다. 상업 영상에 쓰기 전에 사용자에게 알리고, 저장소의 LICENSE와 이슈 답변을 확인하게 한다.

## 다른 스킬·도구와의 관계

- 릴스·화면 녹화의 **소리**를 확인해야 할 때 `timeline`/`describe`를 건다(earshot은 mp4의 오디오 트랙도 읽는다). Claude 판의 `reel-to-skill` 슬라이서는 프레임만 보지만 이 Codex 플러그인에는 그 스킬이 없다. 이 연결은 실제로 돌려 보지 않았다.
- 소리와 무관한 영상 편집·합성은 다루지 않는다.

## 이 스킬이 하지 않는 것

- earshot을 사용자 모르게 설치하거나 모델을 받는 것, MCP 설정을 바꾸는 것.
- 업스트림 코드·문서를 이 저장소로 복사하는 것.
- 측정 없이 "들어 보니 괜찮다"고 말하는 것.
- 사용자의 오디오를 외부로 업로드하는 것(명시적 동의 없이는 `llm` 불가).
