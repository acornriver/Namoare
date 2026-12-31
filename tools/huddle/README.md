# NAMOARE · 세 대를 맞댔을 때 (제안)

2026-12-31. 한 팀 세 사람이 손선풍기 머리를 서로 맞대면 일어나는 장면의 제안이다. 정한 것이 아니다. 사이트 페이지는 `docs/huddle.html`, 직접 맞대 보는 시안은 `docs/huddle/`, 이 폴더는 그것을 만드는 스크립트다.

## 파일

| 파일 | 내용 |
|---|---|
| `sound.py` | 세 안(A 공명, B 돌림, C 한 물결)의 31초 소리 시안. `tools/silence/design.py`의 잎·파도·잔향 함수를 불러 쓴다. `python3 sound.py` → `out/*.wav`, `out/timeline.json` (numpy, scipy) |
| `make-sim.py` | `docs/live.html`을 복사해 공명을 넣은 `docs/huddle/index.html`을 만든다. live.html은 건드리지 않는다. live.html이 바뀌면 다시 돌린다 |

사이트의 mp3는 `out/`의 wav를 `ffmpeg -i X.wav -codec:a libmp3lame -q:a 2 docs/audio/huddle/X.mp3`로 바꾼 것이다.

## 시작값

`sound.py`의 `RULE`과 `docs/huddle/index.html`의 `rule` 한 줄에 같은 값이 있다.

| 값 | 뜻 |
|---|---|
| touch 0.3 m, hold 1초 | 세 사람이 서로 0.3 m 안에 1초 모이면 시작 |
| untouch 0.45 m, release 1.5초 | 누구든 0.45 m 밖에 1.5초 있으면 끝 |
| bloom 3초, fade 2.5초 | 이벤트가 피고 지는 시간 |
| breath 6초 | 세 대가 함께 쉬는 바람 숨 |

화음 나눔: H11(자리 0) E4·C#6, H12(자리 1) B4·G#6, H13(자리 2) F#5. 시뮬레이션은 거리를 쓰고, 펌웨어에서는 쌍마다 -35 dBm 이상 맞닿음, -42 dBm 아래 떨어짐으로 바꿔 쓰는 안이다(실측 전).
