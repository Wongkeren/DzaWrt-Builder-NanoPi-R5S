#!/usr/bin/env python3
"""Auto-fix wwand hanya profil umum + wwand; modeswitch custom boot."""
import json, os, pathlib, subprocess, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]


def dry(*args):
    proc = subprocess.run(
        ['bash', str(ROOT / 'scripts/build-r5s.sh'), '--dry-run', *args],
        capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def main():
    assert 'wwan_autofix=on' in dry('official-25.12.6', '1024', 'wwand')
    assert 'wwan_autofix=off' in dry(
        'official-25.12.6', '1024', 'modemmanager')
    assert 'wwan_autofix=off' in dry(
        'official-25.12.6', '1024', 'wwand', 'profil=starlink')
    print('PASS rencana-umum-wwand-saja')

    uci = (ROOT / 'files/etc/uci-defaults/99-dzawrt-r5s').read_text()
    assert "sed -i -e '/12d1:15c1/,+5d' /etc/usb-mode.json" in uci
    assert "sed -i -e '/413c:81d7/,+5d' /etc/usb-mode.json" in uci
    print('PASS modeswitch-me909s-dw5821e')

    base = ROOT / 'scripts/wwan-autofix'
    files = sorted(p for p in base.rglob('*') if p.is_file())
    assert len(files) == 5, files
    for f in files:
        data = f.read_bytes()
        assert b'rpcd restart' not in data, f
        assert subprocess.run(['sh', '-n'], input=data).returncode == 0
    setup = ROOT / 'scripts/wwan-autofix-setup.sh'
    assert subprocess.run(['sh', '-n', str(setup)]).returncode == 0
    print('PASS sintaks-tanpa-rpcd-restart')

    with tempfile.TemporaryDirectory() as td:
        r = pathlib.Path(td)
        for f in files:
            dst = r / f.relative_to(base)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(f.read_bytes())
        (r / 'etc').mkdir(exist_ok=True)
        (r / 'etc/usb-mode.json').write_text(json.dumps({
            '12d1:15c1': {'*': {'msg': [], 'config': 0}},
            '413c:81d7': {'*': {'msg': [], 'config': 0}},
            '1234:5678': {'*': {'msg': [0]}},
            '1199:901f': {'*': {'msg': [], 'config': 1}},
        }, indent=1))
        env = dict(os.environ, DZAWRT_ROOT=str(r))
        for _ in range(2):
            proc = subprocess.run(['sh', str(setup)], env=env,
                                  capture_output=True, text=True)
            assert proc.returncode == 0, proc.stderr
        conf = (r / 'etc/sysupgrade.conf').read_text().splitlines()
        assert len(conf) == len(set(conf)) == 8, conf
        cleaned = (r / 'etc/usb-mode.json').read_text()
        assert '12d1:15c1' not in cleaned
        assert '413c:81d7' not in cleaned
        assert '1234:5678' in cleaned
        assert '1199:901f' in cleaned
    print('PASS setup-idempotent-usbmode')
    print('ALL PASS')


if __name__ == '__main__':
    main()
