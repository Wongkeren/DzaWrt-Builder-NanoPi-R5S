#!/usr/bin/env python3
"""Auto-fix ModemManager hanya profil umum + modemmanager."""
import json, os, pathlib, subprocess, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]

import os, pathlib, subprocess, tempfile

SYSFS = '/sys/devices/platform/soc/usb1/1-1'

def make_env(td, ports, state):
    td = pathlib.Path(td); root = td/'root'; stub = td/'stub'
    (root/'etc/config').mkdir(parents=True); (root/'tmp').mkdir(parents=True)
    (root/'etc/config/network').write_text('config interface\n')
    stub.mkdir()
    statefile = td/'uci-state'; statefile.write_text(state)
    (stub/'uci').write_text(f'''#!/bin/sh
S="{statefile}"
case "$1" in
 -q) shift; exec "$0" "$@" ;;
 show) while IFS='=' read -r k v; do [ -n "$k" ] && echo "$k='$v'"; done < "$S" ;;
 get) v=$(sed -n "s|^$2=||p" "$S" | head -n1); [ -n "$v" ] && echo "$v" || exit 1 ;;
 set) k="${{2%%=*}}"; v="${{2#*=}}"; grep -v "^$k=" "$S" > "$S.tmp" || true; echo "$k=$v" >> "$S.tmp"; mv "$S.tmp" "$S" ;;
 delete) grep -v "^$2=" "$S" > "$S.tmp" || true; mv "$S.tmp" "$S" ;;
 add_list) echo "$2" >> "$S" ;;
 commit|changes) ;;
 *) ;;
esac
exit 0
''')
    (stub/'mmcli').write_text(f'''#!/bin/sh
case "$1" in
 -L) echo "    /org/freedesktop/ModemManager1/Modem/0 [DzaWrt] Adapter" ;;
 -m) printf '%s\n' "  System | device: {SYSFS}" "  Status | state: registered" "  Ports  | ports: {ports}" ;;
esac
''')
    (stub/'pidof').write_text('#!/bin/sh\n[ "$1" = ModemManager ] && echo 123 && exit 0\nexit 1\n')
    for name in ('modprobe','ubus','logger','ifup','ifstatus'):
        (stub/name).write_text('#!/bin/sh\nexit 0\n')
    for f in stub.iterdir(): f.chmod(0o755)
    env = dict(os.environ, PATH=f"{stub}:{os.environ['PATH']}",
               DZAWRT_MM_ROOT=str(root), DZAWRT_MM_SLEEP='0', DZAWRT_MM_TRIES='2')
    return root, statefile, env

def run_worker(worker, ports, state):
    with tempfile.TemporaryDirectory() as td:
        root, statefile, env = make_env(td, ports, state)
        proc = subprocess.run(['sh', str(worker)], env=env,
                              capture_output=True, text=True)
        assert proc.returncode == 0, (proc.stdout, proc.stderr)
        log = (root/'root/.dzawrt-files/modemmanager/autofix.log').read_text()
        return statefile.read_text(), log

def check_worker(worker):
    # PPP/3G -> ModemManager bila ada port net QMI/MBIM/NCM, APN dipertahankan.
    st, log = run_worker(worker, 'wwan0 (net), cdc-wdm0 (qmi), ttyUSB2 (at)',
        "network.wwan.proto=3g\nnetwork.wwan.device=/dev/ttyUSB0\nnetwork.wwan.apn=internet\nnetwork.wwan.service=umts\n")
    assert 'network.wwan.proto=modemmanager' in st, st
    assert f'network.wwan.device={SYSFS}' in st, st
    assert 'network.wwan.apn=internet' in st, st
    assert 'service' not in st, st
    print('PASS ppp-ke-modemmanager-qmi')
    # Interface ModemManager dengan device /dev diperbaiki ke sysfs path.
    st, log = run_worker(worker, 'wwan0 (net), cdc-wdm0 (mbim)',
        "network.wwan.proto=modemmanager\nnetwork.wwan.device=/dev/cdc-wdm0\n")
    assert f'network.wwan.device={SYSFS}' in st, st
    print('PASS device-sysfs-diperbaiki')
    # Belum ada interface modem: dibuat wwan proto modemmanager.
    st, log = run_worker(worker, 'wwan0 (net), ttyUSB1 (at)',
        "network.lan.proto=static\nfirewall.@zone[1].name=wan\n")
    assert 'network.wwan.proto=modemmanager' in st, st
    assert f'network.wwan.device={SYSFS}' in st, st
    print('PASS interface-wwan-dibuat')
    # Hanya serial/AT: PPP cadangan terakhir, tidak dipaksa.
    st, log = run_worker(worker, 'ttyUSB0 (at), ttyUSB1 (ppp)',
        "network.wwan.proto=3g\nnetwork.wwan.device=/dev/ttyUSB0\n")
    assert 'network.wwan.proto=3g' in st, st
    assert 'cadangan terakhir' in log, log
    print('PASS ppp-cadangan-terakhir')
    # Idempotent: jalan kedua tidak mengubah lagi.
    st, log = run_worker(worker, 'wwan0 (net), cdc-wdm0 (qmi)',
        f"network.wwan.proto=modemmanager\nnetwork.wwan.device={SYSFS}\nnetwork.wwan.iptype=ipv4v6\nnetwork.wwan.force_connection=1\n")
    assert 'sudah benar' in log, log
    print('PASS idempotent')


def dry(*args):
    proc = subprocess.run(
        ['bash', str(ROOT / 'scripts/build-r5s.sh'), '--dry-run', *args],
        capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def main():
    assert 'mm_autofix=on' in dry('official-25.12.6', '1024', 'modemmanager')
    assert 'mm_autofix=on' in dry('official-24.10.8', '1024', 'wwand')
    assert 'mm_autofix=off' in dry('official-25.12.6', '1024', 'wwand')
    assert 'mm_autofix=off' in dry(
        'official-25.12.6', '1024', 'modemmanager', 'profil=starlink')
    print('PASS rencana-umum-modemmanager-saja')

    base = ROOT / 'scripts/mm-autofix'
    files = sorted(p for p in base.rglob('*') if p.is_file())
    assert len(files) == 4, files
    for f in files:
        data = f.read_bytes()
        assert b'rpcd restart' not in data, f
        assert subprocess.run(['sh', '-n'], input=data).returncode == 0
    setup = ROOT / 'scripts/mm-autofix-setup.sh'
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
        assert len(conf) == len(set(conf)) == 7, conf
        cleaned = (r / 'etc/usb-mode.json').read_text()
        assert '12d1:15c1' not in cleaned
        assert '413c:81d7' not in cleaned
        assert '1234:5678' in cleaned
        assert '1199:901f' in cleaned
    print('PASS setup-idempotent-usbmode')

    check_worker(base / 'usr/sbin/dzawrt-mm-autofix')
    print('ALL PASS')


if __name__ == '__main__':
    main()
