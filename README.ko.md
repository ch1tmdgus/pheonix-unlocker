# pheonix unlocker

[English](README.md) | [한국어](README.ko.md)

macOS Apple Silicon용 Discord Phoenix의 로컬 접근 제한을 수정하는 도구입니다.

**원본 클라이언트는 사용자가 직접 다운로드하여 설치해야 합니다.** 이 저장소는 원본 앱을 포함하거나 다운로드·배포하지 않습니다. Discord와 제휴하거나 공식 승인을 받은 도구가 아닙니다.

| 플랫폼 | 상태 |
| --- | --- |
| macOS · Apple Silicon (ARM64) | 사용 가능 — 빌드 2498에서 검증 |
| Windows | **Coming soon** |
| macOS · Intel | 지원하지 않음 |

## 한 줄로 사용하기

Discord Phoenix를 **Command+Q로 완전히 종료**한 뒤 실행하세요.

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/pheonix-unlocker/main/install.sh | bash -s -- --lang ko
```

> **저장소 설정:** 업로드 후 두 README의 `YOUR_USERNAME`을 본인 GitHub 사용자명으로 바꾸세요. 기본 브랜치는 `main`이어야 하며, 다른 이름이면 URL도 수정해야 합니다. 저장소를 공개한 뒤 명령어를 사용할 수 있습니다.

기본 앱 경로는 `/Applications/Discord Phoenix.app`입니다. Python 3와 macOS의 `codesign` 명령이 필요하며, 의존 프로그램은 자동 설치하지 않습니다. 실행 중인 앱이 감지되면 종료 후 다시 실행하도록 안내하고 중단합니다. 앱 파일에 쓰기 권한이 없을 때만 Mac 관리자 암호를 요청합니다.

일반 Discord 로그인과 2단계 인증은 계속 필요합니다. 로컬 클라이언트의 사용 대상 판정만 수정하며, 계정을 생성하거나 타인의 데이터 접근 권한을 부여하지 않습니다.

### 변경 없이 호환성 확인

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/pheonix-unlocker/main/install.sh | bash -s -- --lang ko --check
```

### 앱 경로 직접 지정

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/pheonix-unlocker/main/install.sh | bash -s -- --lang ko --app "$HOME/Applications/Discord Phoenix.app"
```

## 백업과 복원

설치된 앱을 수정하기 전에 전체 앱을 아래 경로에 백업합니다.

```text
~/Library/Application Support/pheonix-unlocker/backups/<타임스탬프>/
```

같은 앱 경로에 해당하는 최신 백업 복원:

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/pheonix-unlocker/main/install.sh | bash -s -- --lang ko --restore
```

별도 경로를 사용했다면 동일한 `--app`, `--backup-dir` 옵션을 붙이세요. 복원 전 현재 앱도 백업합니다. 따라서 복원을 반복한다고 과거 백업을 순서대로 복원하지는 않습니다. 가장 최근 백업은 복원 직전 상태일 수 있습니다. 이전 백업은 타임스탬프별 폴더에서 직접 찾을 수 있습니다.

## 호환성과 동작

- 검증한 버전은 macOS ARM64용 Discord Phoenix **0.1.0, 빌드 2498**입니다. 다른 버전·기기에서는 아직 검증하지 않았습니다.
- 고정 파일 위치 대신 알려진 함수의 명령어 패턴으로 위치를 찾습니다. 주소 재배치 필드는 일부 제외하지만, 컴파일 방식이나 코드가 달라지면 호환되지 않을 수 있습니다.
- 일치하는 함수가 정확히 하나일 때만 진행합니다. 알 수 없거나 중복된 패턴이면 앱을 변경하지 않습니다.
- 이미 수정된 앱은 건너뜁니다. 업데이트로 패치가 덮어써질 수 있으므로 업데이트 후 호환성을 다시 확인하세요. 모든 향후 버전의 동작을 보장하지 않습니다.
- 임시 복사본을 수정하고 임시 코드 서명과 검증을 마친 뒤 설치합니다. 설치 실패 시 백업 복원을 시도합니다.
- 비밀번호, 토큰, 계정 데이터베이스, 메시지를 읽거나 업로드하지 않습니다. 백업 대상도 앱 번들뿐입니다.
- 재서명으로 앱 서명이 달라져 macOS나 앱에서 권한을 다시 요청할 수 있습니다. 서버 측 변경으로 사용이 제한될 수도 있습니다.

내장된 체크섬은 설치 파일의 우발적인 손상을 감지하며, GitHub 게시자의 신원을 인증하지는 않습니다. 다운로드한 코드를 바로 실행하는 대신 소스를 검토하고 로컬에서 실행할 수도 있습니다.

```bash
python3 patcher.py --lang ko --check
python3 patcher.py --lang ko
```

## 저장소 관리

```bash
python3 -m unittest discover -s tests -v
python3 build_installer.py
bash -n install.sh
```

`patcher.py`를 수정했다면 `install.sh`도 다시 생성해 함께 커밋하세요. 설치 스크립트에는 Python 소스가 내장되며, 실행 중 추가 네트워크 요청은 하지 않습니다.

## 라이선스

이 도구의 직접 작성한 스크립트와 문서는 MIT 라이선스로 제공합니다. 원본 클라이언트에 대한 소유권이나 이용 허락을 부여하지 않습니다.
