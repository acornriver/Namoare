# NAMOARE · 나모아레

[**메인 기획 페이지**](https://acornriver.github.io/Namoare/)　·　[9인 리허설](https://acornriver.github.io/Namoare/live.html)　·　[기여 방법](CONTRIBUTING.md)

세 사람이 함께 걸으며 잎과 파도 사이의 소리를 듣는다. 가까워지면서 겹치거나 사라지는 감각을 시험하는 참여형 설치 작업이다. 실내 공간과 장치는 실측 전이다.

공개 기획은 [docs/index.html](docs/index.html)에서 편집한다. [실내 걷기](docs/indoor.html), [9인 리허설](docs/live.html), [비콘 배치](docs/field.html)는 각각 브라우저에서 열 수 있다. USB와 OSC 브리지는 로컬 실행 환경이 필요하다. 부품은 [구매표](https://namoare.acornriver.work/buy.html)에서 본다.

## 내 컴퓨터에서 실행하기

Code 메뉴의 Download ZIP으로 전체를 받아 압축을 푼다. 파일 하나만 따로 받으면 실행되지 않는다. Windows 기준이다.

| 하고 싶은 일 | 여는 파일 | 필요한 것 |
| --- | --- | --- |
| 소리와 화면 리허설 | NAMOARE-Live.html | Chrome 또는 Edge |
| TouchDesigner로 값 보내기 | NAMOARE-Live.cmd | Node.js 20 이상 |
| 보드 펌웨어 빌드 | NAMOARE-Build.cmd | uv, 인터넷 |

자세한 순서는 [리허설과 보드 사용법](media/Live.md)에 있다. 2026-12-24에 여섯 환경의 빌드가 모두 성공했다. 첫 빌드는 20분 안팎, 저장 공간은 약 5 GB가 든다. 빌드하지 않으려면 [완성된 펌웨어 파일](firmware/README.md)을 쓴다. 실제 보드 동작은 아직 확인하지 않았다.

## 작동 손선풍기

비콘과의 신호 세기에 따라 소리와 팬이 바뀌는 시제품이다. [출력, 회로, 펌웨어](hardware/fan/README.md)와 [만드는 방법](https://namoare.acornriver.work/fan.html)을 본다. 실물 시험 전이다.

## 손잡이 시험기

보드를 끼워 들고 다니며 신호 세기를 재는 3D 출력물이다. [출력과 조립 방법](hardware/wand/README.md). 출력 전이다.

## 하드웨어 개발 기록 · v0.3

## KiCad에서 먼저 보기

[작업 프로젝트](hardware/namoare.kicad_pro)를 열어 회로도와 PCB를 확인한다. [배선표와 시험 조건](hardware/TEST.md), [회로도 PDF](hardware/generated/sheet.pdf), [전원 해석 그래프](NAMOARE-rail.html)를 함께 제공한다. 현재는 66 × 42 mm 탁상 실험용 보드다. 착용과 발주 전 단계다. 모듈을 얹는 [PCB 0.4 설계안](hardware/rev04/TEST.md)은 별도 폴더에 있으며 컴퓨터 검사만 마쳤다.

서울예술대학교 남산캠퍼스에서 3인 3팀이 걷는 작업. 관객은 [손선풍기](hardware/fan/README.md)를 들고 걷는다. 헤드셋은 보류안이며 다시 검토할 조건은 [기획 결정](docs/planning/기획-결정.md)에 있다. 9대 운영과 2대 예비를 가정한다. 마지막에는 도우미가 나뭇잎을 가리키고 관객은 손선풍기를 멈추고 약 1분 동안 바라본다. 이 시간에는 장치가 관객에게 추가 신호를 줄 필요가 없다.

## 첫 실행

- NAMOARE-3teams.html을 열면 실측 전의 가상 동선과 개인 반응을 각각 조작할 수 있다.
- Node 20 이상에서 `node tools/test.mjs`로 MCP 통신과 예산 두 시나리오를 검사한다. 설계 파일이 없으면 ERC와 DRC는 오류를 반환한다. MCP OK는 보드 합격을 뜻하지 않는다.
- Windows PowerShell에서 `.\setup.ps1`은 검사만 실행한다. 옵션은 따로 실행할 수 있다. -Git은 로컬 저장소 초기화, -Mcp는 Codex에 namoare 서버 등록, -KiCad는 winget 설치, -Firmware는 uv를 통한 PlatformIO 설치와 세 환경 빌드다. Node, Git, Codex CLI, winget, uv가 각각 필요하다. MCP 등록 후 새 세션에서 확인한다. GitHub 푸시와 기기 플래시는 자동 실행하지 않는다.
- 전역 설정을 건드리지 않고 프로젝트 전용 Codex를 시작하려면 Windows PowerShell 7에서 `.\NAMOARE-Codex.ps1`을 실행한다. `.\NAMOARE-Codex.ps1 mcp get namoare`로 확인할 수 있다. VS Code용 설정은 .vscode/mcp.json에 있다.
- Windows에서 NAMOARE-Codex.cmd를 다시 실행하면 MCP 0.3의 8개 도구를 읽는다. `node tools/test.mjs --kicad`는 작업 원본과 KiCad 예제의 검사, ngspice 조건 변경, 별도 생성본 재생성을 시험한다. 이 명령은 hardware/generated 안의 생성 파일을 교체한다. 해당 폴더에서 직접 편집하지 않는다.
- 1차 실험 견적은 docs/prototype.csv 및 `node tools/namoare.mjs prototype`을 사용한다. 11대 예산과 별도다. 무선 3대는 49,890원, 손선풍기 1대분과 공구까지 포함하면 116,336원이다. 2026년 12월 24일 조회 기준이며 주문 직전에 가격과 재고를 다시 확인한다. 점퍼선만 보유한 것으로 본다. 팬은 빵판에서 MOSFET으로 켜고 끄며 질감만 시험한다. 귀덮개와 블로워는 헤드셋 보류 품목이라 합계에서 뺐다. 소리와 팬은 fan11 펌웨어만 다룬다.

## 팀 작업

1. 민혁 · src/main.cpp와 platformio.ini에서 비콘 1번과 헤드셋 11번, 12번을 따로 빌드한다. 보드마다 고유 ID를 배정한다. ESP-IDF 5 계열이며 통신만 시험한다. 전원 인가 후 115200 baud로 수신 CSV를 확인한다. 거리별로 정면, 뒤돌기, 출입문 통과를 반복하고 30초씩 기록한다. 수신이 없을 때도 경과 시간을 따로 남긴다.
2. 은지 · media/sample.csv는 TouchDesigner Table DAT용 가상값이다. 필드는 수신기 부팅 후 ms, 수신기 ID, 송신기 ID, 비콘 여부, 순번, RSSI(dBm) 순이다. 8비트 순번은 255 다음 0이다. 송수신기 쌍별로 집계하고, 900ms 미수신 시 누락으로 표시하는 것부터 테스트한다. 여러 기기의 시계는 동기화되지 않는다. 실제 OSC 브리지는 이후 단계다.
3. 계승 · hardware/cover.scad는 반투명 평판 모형이다. OpenSCAD F5로 입체 미리보기, F6 후 DXF 출력. 치수는 임시다. 종이로 먼저 잘라 컵 곡률, 브래킷 회전, 나사 간격, 내부 깊이와 배선 여유를 실측한다. 기존 셸이 불투명하면 평판 아래 외측 공간에 부품을 배치해야 비친다. 흡배기구와 망은 팬 선택 후 결정한다.

브랜치 예시로 firmware/radio, media/dropout, hardware/cover를 쓴다. 기획 PDF와 중복 HTML은 커밋 대상에서 뺐다.

## 예산과 헤드셋 착용 시험(보류안)

docs/bom.csv는 가격과 임시 단가를 구분한다. estimate는 손선풍기 11대 기준으로 1,536,069원이다. 헤드셋 보류안은 2,183,078원이다(단가는 docs/bom-headset.csv). 공통비 873,000원은 실험 15만, 비콘 6대 18만, 설치물 20만, 전원·케이블 10만, 현장 자재 10만, 예비비 14.3만이다. PC 브리지용 보드는 아직 들어 있지 않다. PC와 화면 대여료는 제외했다. 팬, 전원, 저장장치와 가공비는 확정 전이다.

헤드셋을 다시 검토할 때의 절차다. 1차 비교는 착용하지 않은 상태에서 진행한다. FQ-006과 FQ-042를 한 번에 하나씩 같은 위치에 고정한다. 출력은 음소거로 시작해 시험용 저레벨 잡음으로 확인한다. 팬을 껐다 켜며 마스킹과 진동을 비교한다. 최대 입력과 부팅·재연결 시 피크를 귀 모사 커플러로 측정하고 출력 제한을 검증한 뒤 착용한다. 정격 W는 청취 음량 기준이 아니다. 팬 보호망, 발열, 끼임과 인솔 신호 인지 여부도 확인한다. 개조품은 청력 보호구로 사용하지 않는다.

