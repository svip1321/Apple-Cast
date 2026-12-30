<p align="center"><img src="apple_cast_logo_n.png" alt="Apple Cast" width="112"></p>

# Apple Cast · Windows용 무선 화면 미러링

[简体中文](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

Windows용 AirPlay 화면 미러링 및 오디오 수신 앱입니다. 선택적으로 실험적 양방향 AirDrop 파일 전송을 사용할 수 있습니다.

> 현재 정식 버전 **v2.0.5**, 이전 버전 v2.0.3, v2.0.2 및 v1.0.1(이전 태그 v2026.12.04). [v2.0.5 Release](https://github.com/svip1321/Apple-Cast/releases/tag/v2.0.5)

### v2.0.5 · Windows 11 호환성 핫픽스 (2026-12-30)

- Windows 11에서 화면은 보이지만 키보드와 마우스가 반응하지 않는 문제를 수정합니다. 입력 및 포커스를 방해할 수 있는 레이어드 둥근 모서리 구현을 되돌리고 창 버튼과 애니메이션은 유지합니다.
- 화면 절전 이후 재연결 시 GStreamer 디코더 출력을 복구하고, 창 버튼을 가리는 투명 드래그 레이어를 수정하며 일반 화살표 커서를 사용합니다. 모서리 크기 조절은 유지합니다.
- v2.0.1–v2.0.4 및 기존 설치 경로를 감지하여 이전 프로그램/미러링 프로세스와 기존 선택적 AirDrop 서비스를 중지한 후 업데이트합니다. 사용자 데이터는 유지하고 드라이버는 자동 설치하지 않습니다.
- 화질, 오디오·비디오 지연 설정 및 AirDrop 개선은 변경하지 않았습니다. 개발자 보고: H.265 15회, H.264 6회 시작 및 각 60프레임의 화면 절전 복구 모의 테스트 2회 성공. MSI는 회귀 테스트 67개, 로컬 서비스 6회, 설치 파일 1,131개 검증을 통과했습니다. Windows 11/iPhone 실기기 검증은 추가 확인이 필요합니다.

### v2.0.3 · 창, AirPlay 및 AirDrop 업데이트 (2026-12-30)

- **창:** 현재 `main.pyw`를 Python, pywebview(WebView2), C++ 네이티브 창 구성 요소와 함께 패키징하고 기존 HTML/CSS/JS를 유지합니다. 기존 제목 표시줄 대신 오른쪽 위 닫기, 최소화, 최대화/복원 버튼과 마우스 오버 피드백을 적용합니다. 이동, 크기 조절, 테마 및 고 DPI를 유지하며 Windows 10은 호환 경로를 사용합니다.
- **AirPlay:** 최신 UxPlay/GStreamer 엔진과 개선된 네이티브 미러링 창 제어를 포함합니다. CPU/GPU 디코딩, 1080p/1440p/2160p, H.264/H.265, WASAPI 및 무손실 오디오를 유지합니다. 수신 서비스 시작/종료, 로컬 RTSP 응답, 장치 열거 및 프로세스 정리를 검증했으며 화질과 지연은 하드웨어와 네트워크에 따라 다릅니다.
- **AirDrop:** NekoDrop 엔진을 유지하고 지속 검색, 새로 고침, BLE/연결 복구, 송수신 시간 제한, 늦은 수신 확인, 취소 및 작업 정리 로직을 수정했습니다. 선택적 드라이버와 서비스는 별도 구성하며 MSI가 자동 설치하지 않습니다. 호환성은 하드웨어에 따라 다릅니다.
- **설치 및 검증:** 7개 언어(미지원 시 영어), 바탕 화면/시작 메뉴 바로가기, 제거, 설치 경로 및 사용자 데이터 분리를 유지합니다. 인터페이스 31개, AirPlay 4회 및 AirDrop 2회 로컬 서비스 시작/종료, 실제 엔진 양방향 루프백 전송을 포함한 67개 회귀 테스트, 설치 파일 1,131개 추출 일치 검증을 통과했습니다. 이번 빌드의 실제 iPhone 무선 영상/음성 및 양방향 AirDrop은 아직 검증하지 않았습니다.

> 아래 v2.0.3, v2.0.2 설명은 이전 버전의 참고 자료입니다. 현재 소스 및 MSI 빌드는 [SOURCE.md](SOURCE.md) 및 [빌드 안내](packaging/msi-v2.0.5/README.md)를 참조하세요.

**2.0.2 설치 업데이트:** 원래 논리 창 크기 1200×720 유지, DPI는 물리 픽셀 변환에만 적용하고 WebView 레이아웃과 영상 비율은 변경하지 않음. MSI 첫 화면의 7개 언어 중 지원되는 시스템 기본 언어 자동 선택, 미지원은 영어, 수동 변경 가능. 바탕화면/시작 메뉴 바로가기와 표준 Windows Installer 대화형 제거를 호출하는 `uninstall.exe` 생성, 개인 데이터 유지. AirDrop 드라이버 별도 관리, 시스템 알림/UAC/창 모서리는 Windows 제어.

설치 경로 규칙: `C:\TEMP` 선택 시 `C:\TEMP\Apple Cast`에 설치, 마지막 폴더가 이미 Apple Cast면 중복 생성하지 않고 그대로 사용합니다.

## 1. 새 기능과 개선 사항

- AirPlay 화면 미러링, ALAC 오디오 전용, 적응형의 세 모드. 실제 협상된 해상도 및 코덱 표시.
- 실험적 양방향 AirDrop: 주변 기기 검색, 파일 선택/끌어놓기, 전송 진행률 원형 표시, 취소 및 실제 완료 응답.
- GPU 디코더 및 WASAPI 출력 장치 열거/선택/새로 고침, 장치 이용 가능 여부 검사.
- 7개 언어, 밝은/어두운/시스템 테마, 접이식 메뉴, 모서리, 스프링 애니메이션, 확인 카드.
- 폴더형 및 검증된 자동 압축 해제 단일 EXE, 로컬 설정 보관/백업, 프로세스 정리, 진단 및 별도 AirDrop 관리.

AirPlay는 네트워크 기반입니다. PC는 같은 LAN에 유선으로 연결할 수 있지만 USB 미러링 또는 스마트폰 터치/키보드/마우스 원격 제어가 아닙니다. 고정 120fps, 지연 0, DRM 콘텐츠 및 모든 기기 호환을 보장하지 않습니다.

## 2. 요구 사항

Windows 10/11 x64, .NET Framework 4.8, [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). 배포 패키지는 별도 Python 설치 불필요. 기본 AirPlay 실측 환경은 iOS 27 및 Windows 10/11이며 다른 iOS 버전, iPadOS, macOS 송신 기기는 일괄 검증되지 않았습니다.

일반 AirPlay는 상호 접근 가능한 LAN과 기기 검색만 필요하며 PC는 Ethernet/Wi-Fi 모두 가능. Bluetooth 또는 AirDrop 드라이버는 필요하지 않습니다. Direct3D H.264/H.265 하드웨어 디코딩을 권장하고 CPU 디코딩으로 대체할 수 있습니다. 실험적 AirDrop은 Windows x64 빌드19041 이상, 기본 게이트웨이가 있는 PCI 유선 LAN, 호환되는 비어 있는 PCIe/USB 무선 어댑터, 능동 검색용 BLE 광고 기능 필요. [NekoDrop v3.7.4](https://github.com/zheznanohana/nekodrop/releases/tag/v3.7.4).

## 3. 설치와 첫 실행

1. 신뢰할 수 있는 전체 배포 패키지 확보. 폴더형은 모두 압축 해제하고 `AppleCast.exe`와 함께 `components/`, `runtime/`, `tools/`, `licenses/`, 빈 `data/` 폴더를 유지. EXE만 복사하지 마세요. `portable/`은 필요하지 않음.
2. 단일 파일형은 `win_exe/portable/AppleCast.exe`만 복사. 최초 실행 시 `%LOCALAPPDATA%\Apple Cast\packages`에 해제·검증하며 이후 같은 버전을 재사용. 설정과 기기 정보는 `%LOCALAPPDATA%\Apple Cast\data`에 유지. 충분한 공간 확보, 종료 후 사용하지 않는 버전 폴더만 정리하고 data 유지.
3. WebView2가 없으면 Microsoft x64 Evergreen Runtime 설치. Windows 11 Smart App Control이 서명되지 않은 구성 요소를 차단하면 전역 보안을 끄기보다 신뢰되는 서명본 확보 또는 관리자 검토를 권장.
4. 일반 AirPlay는 바로 사용하며 AirDrop은 선택적 별도 설정 필요.

**MSI 2.0.5:** 해당 MSI를 실행하고 설치 경로(기본 C:\Program Files\Apple Cast)를 선택, 시작 메뉴 실행 및 Windows 설정에서 제거. 개인 설정·로그·WebView2 캐시는 %LOCALAPPDATA%\Apple Cast\data에 보관. MSI에서 AirDrop 드라이버를 자동 설치하지 않음. 7절과 [MSI 설치 안내](INSTALL-MSI.md) 참고. 서명 없는 테스트 패키지는 Store 인증본이 아닙니다.

## 4. 기기 연결 방법

| 수신 모드 | Apple 기기 | PC |
|---|---|---|
| 화면 미러링 | 제어 센터 → 화면 미러링 → 수신 장치 이름 | 별도 창의 영상 및 소리 |
| 무손실 오디오 · ALAC | 음악 카드 → AirPlay 오디오 출력 → 수신 장치 | 오디오만, 로그에서 코덱 확인 |
| 적응형(기본) | 두 경로 중 하나 | 두 가지 연결 대기 |

같은 LAN에 연결. 식별하기 쉬운 수신 이름 입력(UTF-8 1~50바이트, 큰따옴표·시작 하이픈·끝 역슬래시 금지). 모드, 품질, 디코더, 오디오 출력 선택 후 수신 시작. 방화벽은 신뢰하는 개인 네트워크에만 허용. iPhone/iPad 해당 메뉴에서 이름 선택; Mac 제어 센터/오디오 출력 시도 가능하나 전체 실측 미완료. 실제 수신 크기/코덱/GPU 확인. 송신 기기 연결 해제 시 다음 연결 대기. 설정 변경 시 수신 정지→수정→재시작→재연결. 미러링 창 닫으면 수신 종료, 제어판 종료는 확인창, 중복 실행은 알림 표시.

## 5. 영상, 음성, 창 설정

| 항목 | 설정/요청 |
|---|---|
| 1080p | 1920×1080 @ 60fps 호환 |
| 1440p(기본) | 2560×1440 @ 60fps, HEVC 요청 |
| 2160p | 3840×2160 @ 60fps, HEVC 요청 |
| 자동 GPU/선택 GPU | Direct3D 하드웨어 디코더 우선 |
| CPU 멀티스레드 | 소프트웨어 디코딩 |
| WASAPI(기본) | 기본 또는 열거된 출력 장치, 낮은 지연 옵션 |
| DirectSound / 자동 | 대체 오디오 출력 |
| 오디오 호환 | 송신 타임스탬프 대기 생략, 동기화 영향 가능 |

실제 수신 해상도와 프레임은 송신 기기·네트워크·코덱·하드웨어에 따라 결정됩니다. 로그 `ALAC 44100/16/2`는 해당 세션의 Apple Lossless 44.1kHz/16비트/스테레오 의미. 미러링 소리는 AAC-ELD일 수 있으며 항상 무손실/비트 퍼펙트를 보장하지 않습니다.

제어판 초기 1200×720, 최소 460×560. 수정 엔진 별도 영상 창은 원래 자리에서 페이드 인/아웃, 영상 비율 유지. 영상 왼쪽 버튼으로 이동, 모서리 안쪽 드래그로 비율 유지 확대/축소, 상단에 전체화면/복원·최소화·닫기. 시스템 및 엔진 지원 시 기본/iPhone 스타일/적응형 모서리. 가로/세로는 실제 영상에 맞추고 동작 줄이기 설정 고려.

## 6. 인터페이스 및 독자적 상호작용

품질/하드웨어/AirDrop/오디오/언어/테마/추가 옵션의 통합 접이식 메뉴, 펼치면 보이는 위치로 이동. 중국어 간체, 영어, 독일어, 스페인어, 프랑스어, 일본어, 한국어 7개 언어. 밝은/어두운/시스템 연동. 독자적 레이아웃, 정보 계층, 카드, 문구, 색상, 아이콘 상호작용, 스프링 곡선과 전환. 키프레임을 브라우저 렌더러에 전달하며 Python에서 화면마다 연속 입력하지 않는 구조. 실제 성능 측정 필요. 로그 맨 위 하드웨어 상태, 임시 경고, 종료 확인 모달; AirDrop 기기 카드/전송 링. 아바타는 로컬 표시 전용이고 iPhone 연락처 사진을 바꾸지 않음.

## 7. 실험적 AirDrop 설정과 송수신

필요 없으면 끄세요. **일반 AirPlay에는 AirDrop 드라이버 설치가 필요 없습니다.** 전체 소스/배포물의 `runtime/airdrop/README.md` 상세 안내 참조.

1. PC 유선 LAN 연결 및 확인, Wi-Fi 연결 해제하되 호환 무선 어댑터 활성 및 비워 둠. PC Bluetooth, iPhone Wi-Fi/Bluetooth 켜기. 원래 WLAN 드라이버 보관, 기존 NekoDrop 서비스/설정 덮어쓰기 금지, 관리 장비는 관리자 승인 확인.
2. 수신 정지 → AirDrop → 검사 및 구성(제어판 버튼) 또는 `tools/AirDrop.cmd`. 메뉴 **3** 읽기 전용 검사, **1** 설치, **4** 업데이트, **2** 제거, **0** 종료. 설치/업데이트 전 Apple Cast와 NekoDrop 종료, 변경사항 읽고 Y/UAC 관리자 승인.
3. 앱 열기 → AirDrop 체크 → 수신 시작. 서비스는 필요한 때 실행되며 수신 종료 시 무선 어댑터 반환 요청. 호환되지 않으면 옵션을 끄고 일반 AirPlay 사용.
4. **수신:** 연결 기기 옆 원형 AirDrop 아이콘 → 수신 폴더 지정(기본 바탕화면), iPhone 파일/사진 → 공유 → AirDrop → PC. 송신자 확인 및 수락. 수신 폴더 열기, 기존 파일 자동 이동 없음.
5. **송신:** iPhone 잠금 해제, 필요 시 모든 사람(10분) 임시 설정. 일반 파일 1~100개 선택/드래그, 파일명 확인, 실제 발견 기기 선택, iPhone 확인. 링은 실제 진행률, 수신 응답 후 완료. 카드 닫아도 전송 유지.
6. 송신 중 새로 고침은 송신 취소 버튼으로 바뀌고 현재 송신만 취소. 자동 재전송 없음. 연결/응답 60초, 업로드 진행 정지 45초, 최종 응답 135초, 취소 유예 5초. 응답이 없으면 재전송 전에 상대 기기 파일 확인.
7. 수신은 기본 매번 확인. 기억 옵션은 저장 성공 후 같은 세션에서만 로컬 링크 주소/이름/모델을 비교하며 신원 인증이 아니고 사칭 가능. 신뢰 환경에만 사용. 연결 해제/정지/기억 해제로 초기화. 링크 수신은 계속 확인 필요.

설정 도구는 NekoDropService, 드라이버, 로컬 서명 인증서를 설치하고 SHA-256 검증, 방화벽은 지정 IPv6 링크 로컬 범위 및 엔진 포트로 제한합니다. 로컬 서명은 제조사 서명이 아닙니다. 메뉴2/Y 제거는 어댑터 반환 확인 후 등록된 서비스·프록시 드라이버·규칙·인증서를 제거, 수신 파일은 보존. 이전 드라이버 상태를 완전 복원하지 못할 수 있음. 다른 PC의 개인 키/인증서/기기 정보를 복사하지 마세요.

## 8. 문제 해결

- 시작 불가: x64, WebView2, 전체 패키지 및 시작 진단 확인.
- 수신기 없음: 서비스 실행, LAN 접근, AP/게스트 격리, mDNS, 개인 네트워크 방화벽.
- 검은 화면/끊김: 재연결, 1080p, CPU/다른 GPU, HEVC와 실제 협상 해상도 확인.
- 소리 없음: 정확한 출력 장치와 볼륨, DirectSound/자동/호환 시도. `first packet received`는 패킷 수신, `decoded PCM reached the output pipeline`은 출력 파이프라인 도달을 의미하며 스피커 재생 증명은 아님.
- AirDrop 목록 비어 있음: BLE 광고, 빈 WLAN, iPhone 공개 상태 확인. iPhone 공유→AirDrop 목록을 열어 두고 실제 발견 기기만 선택. BluetoothError(1)은 당시 Windows Bluetooth radio 이용 불가이며 고장 증명 아님. 최종 응답이 없으면 파일 확인 후 수동 재시도.
- [Issues](https://github.com/svip1321/Apple-Cast/issues)에 OS/기기/모드/GPU/네트워크/오디오/재현 단계 및 개인정보 제거된 `data/receiver.log` 제공. 개인 파일/일련 번호/개인 키/인증서/data 전체 공유 금지.

## 9. 전체 소스 실행 및 빌드

64비트 CPython 3.13/3.14/3.15(권장 3.15.2), 빌드는 3.15 필요. Tcl/Tk, WebView2, 전체 구성 요소 필요. 공개 저장소에 일부 파일만 있다면 전체 소스와 적법하게 배포 가능한 런타임 확보.

```bat
cd /d C:\Apple
py -3.15 -m pip install -r requirements.txt
tools\setup-engine.cmd
pyw -3.15 main.pyw
```

기존 호환 UxPlay/GStreamer 경로 지정 가능. MSYS2 UCRT64/GStreamer/mDNS 구성, UxPlay 1.74 개발 커밋 `fbd040e70e754e01fa7e6df810fecd08b6484ada`, 수정 엔진 `uxplay-animated.exe`. 빌드: 64비트 Python3.15, .NET Framework 4.8 C# 컴파일러, 전체 구성 요소 준비 후 `build_win_exe.bat`. PyInstaller onedir 및 C# 자동 압축 해제 도구, 엔진/manifest/라이선스/구조 검증 후 `win_exe/AppleCast.exe`, `win_exe/portable/AppleCast.exe` 생성. 2.0.2은 `native_host/build_native.py`로 C# WinForms WebView2 호스트와 Python 프로세스를 빌드하고 `tools/build_msi.py`, `tools/verify_msi.py`로 MSI 생성 및 검증합니다. [MSI 설치 안내](INSTALL-MSI.md) 참고. 앞 Python/EXE 명령은 이전 호스트의 개발/회귀 참고용입니다.

## 10. 구조

| 경로 | 역할 |
|---|---|
| `main.pyw` | 시작 및 단일 인스턴스 |
| `apple_cast/app.py` | WebView2 호스트/창 브리지 |
| `apple_cast/receiver.py`, `devices.py` | 수신, 프로세스, 설정, 로그, GPU/오디오 |
| `apple_cast/airdrop.py`, `drop_transfers.py` | 선택 서비스, 전송 상태, 응답 |
| `apple_cast/web/` | HTML/CSS/JS, 테마/언어/애니메이션 |
| `tools/`, `runtime/msys64/`, `runtime/source/` | 빌드/엔진/소스 |
| `runtime/airdrop/` | 실험적 설치 및 라이선스 |
| `data/` | 개인 설정·로그·WebView2 프로필, 배포 시 비워 둠 |
| `build_win_exe.py`, `build_win_exe.bat` | 빌드 |
| `AppleCast-LICENSE.txt` | 권리 및 고지 |

2.0.1: C# WinForms 네이티브 WebView2, 기존 HTML/CSS/JS 그대로 유지, 비동기 메시지 브리지 `native_host/bridge.js`, pywebview/pythonnet 없는 Python 백그라운드 `AppleCastBackend.exe`, 독립 UxPlay/GStreamer. 이전 호스트 pywebview 6.2.1. 프레임 속도 보장 없음. NekoDrop/AWDL은 별도의 파일 전송 경로이며 AirPlay 모드가 아님.

## 11. 독자적 디자인, 지식재산권 및 특허

Copyright © 2026 Clumsy Fawn (粗糙的鹿包 / svip1321). 권리 귀속이 확인된 독자 구현: 제어판 정보 계층/레이아웃/색상/문구/카드/아이콘 상호작용의 조합, 스프링 곡선/접이식 메뉴/스크롤 연동/알림/전송 상태, 기기 열거·프로세스 제어·설정 백업·진단, GPL 기반 영상 창 비율/모서리/애니메이션 개선, AirDrop 제어판/전송 큐/취소/시간 제한/응답/설치 및 복구 관리, 단일 파일 검증·버전 재사용·독자 리소스 무결성 검사/복원. 제3자 프로토콜, 엔진, 드라이버, 상표, 심볼에 대한 소유권을 주장하지 않습니다.

**특허 목록:** 검증 가능한 출원/공개/등록 번호, 관할, 청구항, 법적 상태가 제공되지 않았습니다. 출원 중, 등록 또는 독점 특허라고 주장하지 않습니다. 위 목록은 소프트웨어 구현 설명이지 특허권 선언이 아닙니다. 공식 근거가 있는 경우 명칭, 출원인, 국가, 번호, 날짜, 상태와 공식 검색 링크를 기록합니다.

## 12. 업스트림 구성 요소 및 라이선스

| 프로젝트 | 용도 | 라이선스 |
|---|---|---|
| [UxPlay](https://github.com/FDH2/UxPlay) | AirPlay 수정 엔진 | GPL v3 또는 적용 가능한 이후 버전 |
| [GStreamer](https://gstreamer.freedesktop.org/) | 미디어 및 플러그인 | 구성 요소별 |
| [NekoDrop](https://github.com/zheznanohana/nekodrop) v3.7.4 | 실험적 AirDrop | GPL-2.0 및 개별 라이선스 |
| [pywebview](https://github.com/r0x0r/pywebview), [CPython](https://www.python.org/) | 이전 호스트, SDK 빌드 의존성 및 Python 실행 환경 | 각각의 라이선스 |
| [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) | 렌더링 | Microsoft 약관 |
| [MSYS2](https://www.msys2.org/), [PyInstaller](https://pyinstaller.org/) | 빌드 | 각각의 라이선스 |

AWDL, 드라이버, 펌웨어, GPUI의 고지는 `runtime/airdrop/licenses/` 및 배포물 `licenses/` 참조. [구성 요소](https://github.com/svip1321/Apple-Cast/blob/main/COMPONENTS.md), [AppleCast-LICENSE.txt](AppleCast-LICENSE.txt). 수정 UxPlay 바이너리 배포 시 GPL에 따라 저작권/라이선스 및 일치하는 전체 대응 소스와 빌드 스크립트 제공. 독자 부분 라이선스는 업스트림 GPL 등 독립 라이선스 권리를 제한하지 않음. Apple, AirPlay, AirDrop, iPhone, iPad, Mac은 각 권리자의 상표이며 Apple Inc.의 공식 승인/협력/후원 관계 없음.

## 13. 개발자 및 지원

[Clumsy Fawn (svip1321)](https://github.com/svip1321) · 개발자; OpenAI Codex · AI 코딩 지원. [프로젝트](https://github.com/svip1321/Apple-Cast) · [Issues](https://github.com/svip1321/Apple-Cast/issues) · svip1321@gmail.com
