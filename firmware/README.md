# 펌웨어 파일

2026-12-24에 빌드했다. 일곱 가지 모두 성공했다. **실제 보드에는 아직 올려 보지 않았다.** fan11만 소리와 팬을 제어하고 나머지는 통신 시험용이다.

2026-12-31에 fan11에 점검 화면(`screen.hpp`)을 넣고 fan11.bin만 다시 빌드했다. 빌드는 성공했지만 **이 파일도 실제 보드에는 아직 올려 보지 않았다.** 화면이 없어도 그대로 작동하게 만들었다.

| 파일 | 보드 | 하는 일 |
| --- | --- | --- |
| beacon1.bin | 손잡이 시험기 B1 | 비콘 1번. 신호를 계속 보낸다 |
| fan11.bin | [작동 손선풍기](../hardware/fan/README.md) R11 | 비콘 1번의 세기로 소리와 팬을 바꾼다. 버튼으로 멈추고 현장 값을 정한다. 세기도 USB로 내보낸다. receiver11과 번호가 같다 |
| receiver11.bin | 손잡이 시험기 R11 | 수신기 11번. 세기를 USB로 내보낸다. 신호는 보내지 않는다 |
| receiver12.bin | 손잡이 시험기 R12 | 수신기 12번 |
| beacon.bin | 비콘 1번 | 거리 시험용. 받은 세기도 USB로 내보낸다 |
| headset.bin, headset2.bin | 헤드셋 11번, 12번 | 서로 신호를 주고받는다. 사람 사이 거리 시험용 |

비콘 위치와 벽을 시험할 때는 위의 세 개, 두 사람 사이의 거리를 시험할 때는 headset과 headset2를 쓴다. beacon1과 beacon은 번호가 같으니 동시에 켜지 않는다.

## 보드에 올리기

XIAO ESP32-S3 전용이다. 한 대씩 연결한다. 부트로더까지 한 파일에 합쳤으므로 주소는 항상 0x0이다. 보드에 있던 프로그램은 지워진다.

저장소에서 NAMOARE-Build.cmd를 실행한 컴퓨터라면 아래 명령을 쓴다. 폴더는 namsan/field/radio이다.

```powershell
..\..\..\.venv\Scripts\pio.exe run -e beacon1 -t upload
```

파일만 쓴다면 Python에 esptool을 설치하고 실행한다. COM3은 장치 관리자에 나온 번호로 바꾼다.

```powershell
python -m esptool --chip esp32s3 --port COM3 write_flash 0x0 beacon1.bin
```

보드가 잡히지 않으면 BOOT 버튼을 누른 채 USB를 꽂는다. 그래도 안 되면 충전 전용 케이블인지 확인한다.

## 빌드 기록

- PlatformIO Core 6.2.0, espressif32 6.10.0, ESP-IDF 5.4.0
- 앱 공간 1 MB 중 68~72%, 정적 RAM 약 10% 사용. 화면을 넣은 fan11은 73.3%, 정적 RAM 11.0%
- 처음 빌드에 약 20분, 이후 환경 하나에 약 2분. 개발 도구가 약 5 GB를 차지한다.

| 파일 | SHA-256 |
| --- | --- |
| beacon1.bin | ad9396b146bc4b927e1b04f03adce27060cf870d3d9c33e22060be5ee78c7879 |
| fan11.bin | b84d431cc5ff854f95fca29317becfa78aa89688d220700be714584da28fe393 |
| receiver11.bin | 5be3485ffe4efdb72bbf90b546bd51fc62af73d733dd9523005a94dfed94f7ac |
| receiver12.bin | 164bb51064c5e01068cf7983096bf580e816da3d08ef8356ecf6f3ba22ee1b4b |
| beacon.bin | 1f2f1ba6c84f8838b76d40719f1ea5b29ded5074fe97047a796a14dfbad08f0a |
| headset.bin | 97b2d96f69746707cc4f51191953f988f6ab49ae0f06483567de5533acccd066 |
| headset2.bin | 56793f6f9cbfe5fa75a49dfdeb8c7ca7247dc402af3701cca98899210f62494d |