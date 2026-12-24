"""Compile the draft wheel logic on the PC. No serial ports or robot needed."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

here = Path(__file__).resolve().parent
draft = here.parent / 'drafts' / 'ArcEyesV2'
source = (draft / 'ArcEyesV2.ino').read_text(encoding='utf8')


def extract(pattern):
    matches = re.findall(pattern, source, re.S)
    if len(matches) != 1:
        raise ValueError('Review simulation after firmware changes: ' + pattern)
    return matches[0]


with tempfile.TemporaryDirectory(prefix='arc-wheels-') as temp:
    root = Path(temp)
    for header in ('driver/rmt.h', 'soc/gpio_sig_map.h'):
        path = root / header
        path.parent.mkdir()
        path.touch()
    # Include the actual firmware decisions. Only the peripherals are simulated.
    disconnect = extract(r'void disconnectPeer\(\) \{[^{}]*\}')
    watchdog = extract(r'if \(connected && \(!peer\.connected\(\)[^;]+disconnectPeer\(\);')
    (root / 'connection.inc').write_text(
        disconnect + '\nvoid pollPeer() {\n' + watchdog + '\n}\n', encoding='utf8')
    test = here / 'wheel_control_test.cpp'
    if os.name == 'nt':
        vc = Path(os.environ['ProgramFiles']) / 'Microsoft Visual Studio/2022/Community/VC/Auxiliary/Build/vcvars64.bat'
        init = f'call "{vc}" >nul && ' if vc.exists() else ''
        cmd = init + f'cl /nologo /EHsc /std:c++17 /W4 /I. /I"{draft}" "{test}"'
        (root / 'build.cmd').write_text('@echo off\n' + cmd + '\n', encoding='mbcs')
        subprocess.run([os.environ['COMSPEC'], '/d', '/c', 'build.cmd'], cwd=root, check=True)
        exe = root / 'wheel_control_test.exe'
    else:
        exe = root / 'wheel_control_test'
        subprocess.run(['c++', '-std=c++17', '-Wall', '-Wextra', '-I.', '-I', draft,
                        test, '-o', exe], cwd=root, check=True)
    subprocess.run([exe], cwd=root, check=True, timeout=10)
