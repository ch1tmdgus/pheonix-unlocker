#!/usr/bin/env python3
"""pheonix unlocker: local ARM64 Phoenix access-gate patcher."""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import plistlib
import re
import struct
import subprocess
import sys
import tempfile
LANG = "en"
TRANSLATIONS_KO = {'\nCancelled.': '\n사용자가 중단했습니다.', '\nPatch complete. You can now launch Discord Phoenix.': '\n패치 완료. Discord Phoenix를 실행하세요.', 'Quit Discord Phoenix completely (Command+Q), then run this command again.': 'Discord Phoenix를 완전히 종료한 뒤 다시 실행하세요. (Command+Q)', 'This tool supports macOS only.': 'macOS 전용 도구입니다.', 'Do not run the entire script with sudo. Only the installation copy requests elevation when needed.': 'sudo로 전체 스크립트를 실행하지 마세요. 필요한 복사 작업만 자동으로 권한을 요청합니다.', 'Backup integrity check failed. Nothing was restored.': '백업 무결성 검사 실패: 복원하지 않았습니다.', 'The app changed during backup. Installation stopped.': '백업 중 앱이 변경되어 중단했습니다.', 'The backup directory must be outside the app bundle.': '백업 폴더는 앱 바깥에 있어야 합니다.', 'Backup:': '백업:', 'Restore verification failed.': '복원 검증 실패', 'Restore failed. Rolling back to the previous state.': '복원 실패: 작업 직전 상태로 되돌립니다.', 'Restored from:': '복원 완료:', 'Pre-restore backup:': '복원 직전 상태 백업:', 'Installation failed. Restoring the original backup.': '설치 실패: 원본 백업으로 복원합니다.', 'Path to the installed .app bundle': '설치된 .app 경로', 'The installed executable does not match the verified executable.': '설치된 실행 파일이 검증한 파일과 다릅니다.', 'Executable code section not found.': '실행 코드 영역을 찾지 못했습니다.', 'Duplicate executable code sections.': '실행 코드 영역이 중복되어 있습니다.', 'Executable code section exceeds the file bounds.': '실행 코드 영역이 파일 범위를 벗어납니다.', 'Invalid executable header.': '실행 파일의 헤더가 올바르지 않습니다.', 'The executable is truncated.': '실행 파일이 너무 짧습니다.', 'Administrator permission is required to install the app. Enter your Mac password when prompted.': '앱 설치에 관리자 권한이 필요합니다. Mac 암호를 입력하세요.', 'Cannot determine whether the app is running. Stopping without changes.': '앱 실행 상태를 확인하지 못해 중단했습니다.', 'Error:': '오류:', 'Backing up the original app…': '원본 백업 중…', 'Only Apple Silicon ARM64 app binaries are supported.': '이 스크립트는 Apple Silicon ARM64 앱만 지원합니다.', 'No backup exists for this app path.': '이 앱 경로에 해당하는 백업이 없습니다.', 'already patched': '이미 적용됨', 'The app changed during preparation. Installation stopped.': '작업 중 앱이 변경되어 중단했습니다.', 'Truncated Mach-O header.': '잘린 Mach-O 헤더입니다.', 'Invalid segment header.': '잘못된 세그먼트 헤더입니다.', 'Invalid section table.': '잘못된 섹션 테이블입니다.', 'compatible': '적용 가능', 'This is not a supported Discord Phoenix app bundle.': '지원 대상 Discord Phoenix 앱이 아닙니다.', 'Unsupported executable format. An ARM64 Mach-O binary is required.': '지원하지 않는 실행 파일 형식입니다. ARM64 Mach-O 앱이 필요합니다.', 'Restore the latest backup for this app path': '해당 앱 경로의 가장 최근 백업 복원', 'Compatible code:': '호환 코드:', 'Expected exactly one compatible access-gate function. Nothing was changed. This build needs further analysis.': '호환되는 접근 판정 코드가 정확히 1개 발견되지 않았습니다. 앱을 변경하지 않았습니다. 새 버전은 재분석이 필요합니다.', 'Check compatibility without changing the app': '호환성만 확인; 변경 없음'}

def tr(message):
    return TRANSLATIONS_KO.get(message, message) if LANG == "ko" else message

VERSION = '1.0.0'
DEFAULT_APP = '/Applications/Discord Phoenix.app'
DEFAULT_BACKUPS = pathlib.Path.home() / 'Library/Application Support/pheonix-unlocker/backups'
BUNDLE_ID = 'com.discord.DesktopGpui'
SIGNATURE = {'words': [2854093793, 2518720911, 2852193278, 2835708925, 2432779261, 2852127732, 2550136707, 872416416, 1384518152, 946367112, 1895826719, 1409287201, 2953190131, 2435981939, 2432778856, 2835358707, 2432697335, 4177529844, 1384122902, 3019899702, 2432713440, 2853372897, 2550120674, 301997077, 2432737907, 3506479830, 1895828159, 1426063104, 4177530868, 3019899318, 4043350751, 446633972, 2432721888, 2853372897, 2550120662, 301997064, 705168041, 1895827743, 445186741, 2432737907, 4043310740, 1426063073, 301990560, 335544322, 1384120384, 2839903229, 371228191], 'masks': [4294967295, 4227858432, 4294967295, 4294967295, 4294967295, 4294967295, 4227858432, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 2667577375, 4290774015, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4227858432, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4227858432, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4294967295, 4227858432]}
PATCH = bytes.fromhex('20008052c0035fd6')

def locate(data):
    if len(data) < 32:
        raise RuntimeError(tr('The executable is truncated.'))
    if data[:4] != b'\xcf\xfa\xed\xfe':
        raise RuntimeError(tr('Unsupported executable format. An ARM64 Mach-O binary is required.'))
    if struct.unpack_from('<I', data, 4)[0] != 16777228:
        raise RuntimeError(tr('Only Apple Silicon ARM64 app binaries are supported.'))
    pos = 32
    text = None
    for _ in range(struct.unpack_from('<I', data, 16)[0]):
        if pos + 8 > len(data):
            raise RuntimeError(tr('Truncated Mach-O header.'))
        cmd, size = struct.unpack_from('<II', data, pos)
        if size < 8 or pos + size > len(data):
            raise RuntimeError(tr('Invalid executable header.'))
        if cmd == 25:
            if size < 72:
                raise RuntimeError(tr('Invalid segment header.'))
            count = struct.unpack_from('<I', data, pos + 64)[0]
            if 72 + count * 80 > size:
                raise RuntimeError(tr('Invalid section table.'))
            for i in range(count):
                section = pos + 72 + i * 80
                if data[section:section + 16].rstrip(b'\x00') == b'__text' and data[section + 16:section + 32].rstrip(b'\x00') == b'__TEXT':
                    length = struct.unpack_from('<Q', data, section + 40)[0]
                    offset = struct.unpack_from('<I', data, section + 48)[0]
                    if offset + length > len(data):
                        raise RuntimeError(tr('Executable code section exceeds the file bounds.'))
                    if text is not None:
                        raise RuntimeError(tr('Duplicate executable code sections.'))
                    text = (offset, offset + length)
        pos += size
    if not text:
        raise RuntimeError(tr('Executable code section not found.'))
    words, masks = (SIGNATURE['words'], SIGNATURE['masks'])
    anchor = struct.pack('<III', *words[2:5])
    matches, cursor = ([], text[0])
    while True:
        found = data.find(anchor, cursor, text[1])
        if found < 0:
            break
        cursor = found + 1
        start = found - 8
        if start < text[0] or start % 4 or start + len(words) * 4 > text[1]:
            continue
        actual = struct.unpack_from('<' + 'I' * len(words), data, start)
        if not all((actual[i] & masks[i] == words[i] & masks[i] for i in range(2, len(words)))):
            continue
        patched = data[start:start + 8] == PATCH
        original = all((actual[i] & masks[i] == words[i] & masks[i] for i in range(2)))
        if patched or original:
            matches.append((start, patched))
    if len(matches) != 1:
        raise RuntimeError(tr('Expected exactly one compatible access-gate function. Nothing was changed. This build needs further analysis.'))
    return matches[0]

def run(*args):
    subprocess.run([str(a) for a in args], check=True)

def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()

def ensure_closed(app):
    binary = str(app / 'Contents/MacOS/Discord')
    result = subprocess.run(['/usr/bin/pgrep', '-f', '^' + re.escape(binary) + '$'], stdout=subprocess.DEVNULL)
    if result.returncode == 0:
        raise RuntimeError(tr('Quit Discord Phoenix completely (Command+Q), then run this command again.'))
    if result.returncode != 1:
        raise RuntimeError(tr('Cannot determine whether the app is running. Stopping without changes.'))

def install_bundle(source, destination):
    writable = os.access(destination, os.W_OK)
    for root, dirs, files in os.walk(destination):
        if not writable:
            break
        writable = os.access(root, os.W_OK) and all((os.access(os.path.join(root, name), os.W_OK) for name in files))
    command = ['/usr/bin/ditto', str(source), str(destination)]
    if not writable:
        print(tr('Administrator permission is required to install the app. Enter your Mac password when prompted.'), flush=True)
        command.insert(0, '/usr/bin/sudo')
    run(*command)

def make_backup(app, backup_root, build):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    folder = backup_root / stamp
    folder.mkdir(parents=True, exist_ok=False)
    destination = folder / app.name
    print(tr('Backing up the original app…'), flush=True)
    run('/usr/bin/ditto', app, destination)
    record = {'format': 1, 'app_path': str(app), 'build': build, 'bundle': app.name, 'sha256': sha256(destination / 'Contents/MacOS/Discord')}
    (folder / 'backup.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    return destination

def restore(app, backup_root, build):
    selected = None
    for record_path in sorted(backup_root.glob('*/backup.json'), reverse=True):
        record = json.loads(record_path.read_text(encoding='utf-8'))
        if record.get('app_path') == str(app) and record.get('format') == 1:
            if record.get('bundle') != app.name:
                continue
            bundle = record_path.parent / app.name
            if sha256(bundle / 'Contents/MacOS/Discord') != record['sha256']:
                raise RuntimeError(tr('Backup integrity check failed. Nothing was restored.'))
            selected = bundle
            break
    if selected is None:
        raise RuntimeError(tr('No backup exists for this app path.'))
    ensure_closed(app)
    current = make_backup(app, backup_root, build)
    try:
        install_bundle(selected, app)
        if sha256(app / 'Contents/MacOS/Discord') != sha256(selected / 'Contents/MacOS/Discord'):
            raise RuntimeError(tr('Restore verification failed.'))
    except BaseException:
        print(tr('Restore failed. Rolling back to the previous state.'), flush=True)
        install_bundle(current, app)
        raise
    print(tr('Restored from:'), selected)
    print(tr('Pre-restore backup:'), current)

def main():
    global LANG
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument('--lang', choices=['en', 'ko'], default='en')
    LANG = pre.parse_known_args()[0].lang
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lang', choices=['en', 'ko'], default='en', help='Output language / 출력 언어')
    parser.add_argument('--version', action='version', version=VERSION)
    parser.add_argument('--app', default=DEFAULT_APP, help=tr('Path to the installed .app bundle'))
    parser.add_argument('--backup-dir', type=pathlib.Path, default=DEFAULT_BACKUPS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help=tr('Check compatibility without changing the app'))
    mode.add_argument('--restore', action='store_true', help=tr('Restore the latest backup for this app path'))
    args = parser.parse_args()
    if sys.platform != 'darwin':
        raise RuntimeError(tr('This tool supports macOS only.'))
    if os.geteuid() == 0:
        raise RuntimeError(tr('Do not run the entire script with sudo. Only the installation copy requests elevation when needed.'))
    app = pathlib.Path(args.app).expanduser().resolve()
    with (app / 'Contents/Info.plist').open('rb') as stream:
        info = plistlib.load(stream)
    if info.get('CFBundleIdentifier') != BUNDLE_ID or info.get('CFBundleExecutable') != 'Discord':
        raise RuntimeError(tr('This is not a supported Discord Phoenix app bundle.'))
    build = str(info.get('CFBundleVersion', 'unknown'))
    print('pheonix unlocker', VERSION, '| build', build, flush=True)
    backup_root = args.backup_dir.expanduser().resolve()
    if backup_root == app or app in backup_root.parents:
        raise RuntimeError(tr('The backup directory must be outside the app bundle.'))
    if args.restore:
        restore(app, backup_root, build)
        return
    binary = app / 'Contents/MacOS/Discord'
    data = binary.read_bytes()
    offset, patched = locate(data)
    print(tr('Compatible code:'), hex(offset), '|', tr('already patched') if patched else tr('compatible'))
    if args.check or patched:
        return
    ensure_closed(app)
    with tempfile.TemporaryDirectory(prefix='pheonix-unlocker-') as temporary:
        staged = pathlib.Path(temporary) / app.name
        run('/usr/bin/ditto', app, staged)
        edited = bytearray(data)
        edited[offset:offset + 8] = PATCH
        target = staged / 'Contents/MacOS/Discord'
        target.write_bytes(edited)
        run('/usr/bin/codesign', '--force', '--deep', '--sign', '-', staged)
        run('/usr/bin/codesign', '--verify', '--deep', '--strict', staged)
        if binary.read_bytes() != data:
            raise RuntimeError(tr('The app changed during preparation. Installation stopped.'))
        ensure_closed(app)
        backup = make_backup(app, backup_root, build)
        if binary.read_bytes() != data:
            raise RuntimeError(tr('The app changed during backup. Installation stopped.'))
        ensure_closed(app)
        try:
            install_bundle(staged, app)
            run('/usr/bin/codesign', '--verify', '--deep', '--strict', app)
            if sha256(binary) != sha256(target):
                raise RuntimeError(tr('The installed executable does not match the verified executable.'))
        except BaseException:
            print(tr('Installation failed. Restoring the original backup.'), flush=True)
            install_bundle(backup, app)
            raise
    print(tr('\nPatch complete. You can now launch Discord Phoenix.'))
    print(tr('Backup:'), backup)
if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print(tr('\nCancelled.'), file=sys.stderr)
        sys.exit(130)
    except Exception as error:
        print(tr('Error:'), error, file=sys.stderr)
        sys.exit(1)
