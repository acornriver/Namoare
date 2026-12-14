# NAMOARE 03 · 탁상 시험 보드

## 기판을 읽는 순서

상단에서 시작해 J2의 신호 세 줄이 J3와 J4로 나뉘는 경로를 본다. 뒷면은 접지면이다. 좌우 음향은 같은 데이터 버스를 쓰며 각 앰프가 SD 핀 전압으로 담당 채널을 선택한다. 팬의 전원 경로는 J1에서 J5로 이어진다. Q1이 팬의 접지 쪽 전류를 켜고 끈다.

| 위치 | 1번부터 순서대로 | 연결 대상 |
|---|---|---|
| J1 | 외부 5V, GND | 전류 제한 가능한 실험 전원 |
| J2 | BCLK, LRCLK, DIN, GND, FAN_EN | XIAO ESP32-S3의 D3(GPIO4), D4(GPIO5), D5(GPIO6), GND, D8(GPIO7) |
| J3 | BCLK, LRC, DIN, GND, VIN, SD, GAIN | 왼쪽 Adafruit 3006 |
| J4 | BCLK, LRC, DIN, GND, VIN, SD, GAIN | 오른쪽 Adafruit 3006 |
| J5 | 5V, FAN_RET | 2선 팬의 +, 스위칭되는 − |

1번은 사각 패드다. J3와 J4는 선으로 핀 이름을 맞춘다. 앰프를 그대로 꽂지 않는다. XIAO는 별도 USB로 구동하고 J1과 접지만 공유한다. 두 스피커는 각 앰프의 스피커 출력 +와 − 단자 사이에 개별 연결한다. 출력의 −를 공통 접지로 사용하지 않는다. J5의 FAN_RET도 공통 접지에 연결하지 않는다.

## 설계 가정

- J3 SD는 5V에 연결했다. J4의 470 kΩ은 모듈의 1 MΩ 풀업과 내부 100 kΩ 풀다운을 가정하면 5V에서 약 1.19V가 된다. 오른쪽 선택 범위 0.77~1.4V를 실측한다. 다른 제조사 모듈은 먼저 저항 구성을 확인한다. R3와 R4는 3 dB 설정을 의도했다. 이는 음압 제한 기능이 아니다.
- R1 100 Ω, R2 100 kΩ, Q1 AO3400A와 D1 SS14는 켜기·끄기 시험용이다. PWM 지원, 기동 및 정지 전류, 팬의 소음은 미검증이다. 탑재용 팬과 배터리, 충전, 역극성 및 과전류 보호 회로는 확정 전이다.
- C1은 지름 8 mm, 리드 간격 2.5 mm를 가정했다. 극성과 부품 치수를 대조한다. C2, C3는 헤더 부근 100 nF다. 리드선을 짧게 유지한다. 모듈과 하우징은 기판 모델 외부에 있다.
- generated/carrier.csv는 보드 부품 15개 목록이다. 기존 prototype.csv의 95,254원은 모듈 실험 견적이다. PCB 제작과 C1~C3, R1~R5, Q1, D1, 하네스는 별도다.

## 검증 범위

KiCad 10.0.8 기본 규칙으로 ERC, 구리면 다시 채움 후 DRC, 회로도 대조, 내보낸 XML의 44개 핀과 생성기 연결표 비교를 수행했다. 이 검사는 실제 모듈 케이블 순서나 음압, 열, 전원 품질을 보증하지 않는다. 첫 시험은 귀에 착용하지 않고 시작한다. 전원 극성과 단락, 기동 시 J1 전압, J4 SD 전압, 부팅·재연결 시 출력 피크를 차례로 확인한다. 현재 ESP-NOW 펌웨어는 통신 시험만 지원한다.

## 재현

프로젝트 루트에서 Node와 Windows KiCad 10 전체 설치본을 사용한다. 설치 경로가 다르면 KICAD_CLI에 kicad-cli.exe의 전체 경로를 지정한다.

- `node tools/namoare.mjs generate`는 tools/design.py의 정해진 배치와 배선으로 hardware/generated에 재생성한다. 작업 원본은 유지한다. 외부 임의 PCB 자동 라우터나 실시간 GUI 편집 기능은 없다.
- `node tools/namoare.mjs erc`와 `node tools/namoare.mjs drc`는 hardware 바로 아래에 저장된 원본을 검사한다. 편집 중인 내용은 먼저 저장한다. 생성본과 원본은 자동으로 동기화되지 않는다.
- `node tools/namoare.mjs rail_sim`은 별도 프로세스에서 KiCad의 ngspice.dll을 호출한다. MCP 입력 예시는 `{"rail":5,"resistance":0.18,"fan":0.6,"audio":0.45}`다. 전압 V, 왕복 저항 Ω, 팬 기동 A, 앰프 합산 A 순이다. 기본값은 실험 전 가정이다.
- simulation 폴더에는 독립 실행용 .cir 네 개와 CSV, 요약 JSON이 있다. 10 ms 과도해석이다. J1 공급선 저항, C1 ESR 80 mΩ, C1~C3, 우측 채널 선택 분압과 전류 부하를 모델링했다. 기판 수정 후에는 tools/rail.py 모델도 별도로 맞춘다. 실제 모터, 드라이버, 전원 전류 제한과 오디오 파형은 포함하지 않았다. high_R은 0.50 Ω, small_C는 47 µF로 고정한 비교 조건이다.
- 기본 보고서를 다시 만들 때만 KiCad 내장 python.exe로 `tools/rail.py --save` 후 `tools/report.py`를 실행한다. 변경한 시나리오는 MCP 반환값으로 확인한다.

## 참고 사양

[Seeed 핀맵](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) · [Adafruit 모노 앰프 핀과 채널 선택](https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts) · [AO3400A](https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf) · [KiCad CLI](https://docs.kicad.org/10.0/en/cli/cli.html) · [ngspice 공유 라이브러리](https://ngspice.sourceforge.io/shared.html)

