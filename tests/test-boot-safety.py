#!/usr/bin/env python3
"""Uji boot-safety NanoPi R5S DzaWrt di sandbox.

Meliputi: flock installer berbatas waktu dan fd lock tidak
diwariskan anak installer, installer apps/wwand gagal tanpa
penanda .installed dan exit code jujur, redirect DNS AdGuard
hanya sesudah wizard selesai dan listener menjawab, serta
10 siklus reboot simulasi berbagai keadaan dengan LuCI simulasi
yang harus tetap menjawab di tiap siklus.
"""
import http.server
import importlib.util
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
ok = []


def check(name, cond, detail=''):
    ok.append(bool(cond))
    print(('LULUS' if cond else 'GAGAL'), name, detail if detail else '')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pkg = load('inject_packages', ROOT / 'scripts/inject-packages.py')
apps = load('inject_apps', ROOT / 'scripts/inject-apps.py')
wwand_init = (ROOT / 'scripts/wwand-firstboot-init.sh').read_text()
wwand_install = (ROOT / 'scripts/wwand-firstboot.sh').read_text()

# --- Pemeriksaan statis pola boot-safety ---------------------------
for name, text in [('packages', pkg.INIT), ('apps', apps.INIT_APPS),
                   ('wwand', wwand_init)]:
    check(f'init {name}: flock berbatas waktu + fd ditutup (flock -w -o)',
          'flock -w' in text and '-o' in text and 'flock 9' not in text
          and 'exec 9>' not in text)
    check(f'init {name}: timeout keras installer + latar belakang S99',
          'DZAWRT_FIRSTBOOT_TIMEOUT:-900' in text and 'START=99' in text
          and '&' in text and '.installed' in text)
check('installer apps: exit code jujur, bukan selalu 0',
      'exit "$rc"' in apps.INSTALL and '\nexit 0' not in apps.INSTALL)
check('installer wwand: exit code jujur, bukan selalu 0',
      'exit "$rc"' in wwand_install and '\nexit 0' not in wwand_install)
check('uci-defaults AdGuard: tidak mengarahkan dnsmasq sebelum wizard',
      'add_list' not in apps.ADGUARD_DEFAULTS
      and "noresolv='1'" not in apps.ADGUARD_DEFAULTS
      and 'del_list' in apps.ADGUARD_DEFAULTS
      and '127.0.0.1#5353' in apps.ADGUARD_DEFAULTS)
check('penjaga DNS AdGuard: probe berbatas + lepas bersih',
      'PROBE_TIMEOUT' in apps.ADGUARD_GUARD
      and 'release_redirect' in apps.ADGUARD_GUARD
      and 'START=18' in apps.ADGUARD_GUARD_INIT)

# --- Perkakas simulasi ---------------------------------------------
FAKE_UCI = '''#!/usr/bin/env python3
import json, os, sys
state_path = os.environ['FAKE_UCI_STATE']
try:
    state = json.loads(open(state_path).read())
except Exception:
    state = {'server': [], 'noresolv': None, 'yaml': ''}
args = [a for a in sys.argv[1:] if a != '-q']
with open(state_path + '.calls', 'a') as f:
    f.write(' '.join(args) + '\\n')
cmd = args[0] if args else ''
def save():
    open(state_path, 'w').write(json.dumps(state))
if cmd == 'get':
    key = args[1]
    if key.endswith('.server'):
        if state['server']:
            print(' '.join(state['server'])); sys.exit(0)
        sys.exit(1)
    if key.endswith('.noresolv'):
        if state['noresolv'] is not None:
            print(state['noresolv']); sys.exit(0)
        sys.exit(1)
    if key == 'adguardhome.config.config':
        if state.get('yaml'):
            print(state['yaml']); sys.exit(0)
        sys.exit(1)
    sys.exit(1)
if cmd in ('set', 'add_list', 'del_list'):
    key, _, value = args[1].partition('=')
    if key.endswith('.server'):
        if cmd == 'add_list' and value not in state['server']:
            state['server'].append(value)
        elif cmd == 'del_list' and value in state['server']:
            state['server'].remove(value)
        elif cmd == 'set':
            state['server'] = [value]
    elif key.endswith('.noresolv'):
        state['noresolv'] = value
    save(); sys.exit(0)
if cmd == 'delete':
    if args[1].endswith('.noresolv'):
        state['noresolv'] = None
    elif args[1].endswith('.server'):
        state['server'] = []
    save(); sys.exit(0)
if cmd == 'commit':
    save(); sys.exit(0)
sys.exit(0)
'''


class DnsTcpServer:
    """Listener DNS TCP simulasi AdGuard: menjawab atau diam."""

    def __init__(self, port):
        self.port = port
        self.mode = 'respond'
        self.sock = None
        self.thread = None
        self.conns = []

    def start(self):
        deadline = time.time() + 5
        while True:
            self.sock = socket.socket()
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                self.sock.bind(('127.0.0.1', self.port))
                break
            except OSError:
                self.sock.close()
                if time.time() > deadline:
                    raise
                time.sleep(0.2)
        self.sock.listen(5)
        self.sock.settimeout(0.2)
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _loop(self):
        while self.sock is not None:
            try:
                conn, _ = self.sock.accept()
            except (socket.timeout, OSError):
                continue
            self.conns.append(conn)
            threading.Thread(target=self._handle, args=(conn,),
                             daemon=True).start()

    def _handle(self, conn):
        try:
            data = conn.recv(512)
            if self.mode == 'respond' and len(data) >= 14:
                resp = data[2:4] + b'\x81\x80' + data[6:]
                conn.sendall(len(resp).to_bytes(2, 'big') + resp)
            time.sleep(2)
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def stop(self):
        sock, self.sock = self.sock, None
        if sock is not None:
            sock.close()
        for conn in self.conns:
            try:
                conn.close()
            except OSError:
                pass
        self.conns = []


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


class LuciSim:
    def __init__(self):
        handler = type('H', (http.server.BaseHTTPRequestHandler,), {
            'do_GET': lambda self: (
                self.send_response(200), self.end_headers(),
                self.wfile.write(b'LuCI DzaWrt')),
            'log_message': lambda self, *a: None})
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0),
                                                      handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()

    def answers(self):
        try:
            with urllib.request.urlopen(
                    f'http://127.0.0.1:{self.port}/', timeout=2) as r:
                return r.status == 200 and b'LuCI' in r.read()
        except Exception:
            return False


with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    bin_dir = td / 'bin'
    bin_dir.mkdir()
    fake_uci = bin_dir / 'uci'
    fake_uci.write_text(FAKE_UCI)
    fake_uci.chmod(0o755)
    fake_dnsmasq = bin_dir / 'dnsmasq-init'
    fake_dnsmasq.write_text(
        '#!/bin/sh\necho "$1" >> "$FAKE_DNSMASQ_LOG"\nexit 0\n')
    fake_dnsmasq.chmod(0o755)
    guard = td / 'dzawrt-adguard-dns-guard'
    guard.write_text(apps.ADGUARD_GUARD)
    guard.chmod(0o755)
    init_files = {}
    for name, text in [('packages', pkg.INIT), ('apps', apps.INIT_APPS),
                       ('wwand', wwand_init)]:
        p = td / f'init-{name}'
        p.write_text(text)
        init_files[name] = p

    state_path = td / 'uci-state.json'
    dnsmasq_log = td / 'dnsmasq.log'
    agh_port = free_port()
    yaml_path = td / 'adguardhome.yaml'
    server = DnsTcpServer(agh_port)
    luci = LuciSim()

    def set_uci(server_list, noresolv):
        state_path.write_text(json.dumps(
            {'server': server_list, 'noresolv': noresolv, 'yaml': ''}))

    def get_uci():
        return json.loads(state_path.read_text())

    def guard_env(**extra):
        env = dict(os.environ)
        env.update({
            'DZAWRT_AGH_UCI': str(fake_uci),
            'DZAWRT_AGH_YAML': str(yaml_path),
            'DZAWRT_AGH_PORT': str(agh_port),
            'DZAWRT_AGH_LOG': str(td / 'guard.log'),
            'DZAWRT_AGH_STATE': str(td / 'guard.fails'),
            'DZAWRT_AGH_DNSMASQ_INIT': str(fake_dnsmasq),
            'DZAWRT_AGH_FORCE_RELOAD': '1',
            'DZAWRT_AGH_PROBE_TIMEOUT': '1',
            'DZAWRT_AGH_INTERVAL': '0',
            'FAKE_UCI_STATE': str(state_path),
            'FAKE_DNSMASQ_LOG': str(dnsmasq_log),
        })
        env.update(extra)
        return env

    def run_guard(mode='once', **extra):
        t0 = time.time()
        r = subprocess.run(['sh', str(guard), mode], env=guard_env(**extra),
                           capture_output=True, text=True, timeout=30)
        return r, time.time() - t0

    def run_init(name, marker, installer, log, lock, lock_wait='5',
                 timeout_s='5', extra_env=None, watch_luci=False):
        env = dict(os.environ)
        env.update({
            'DZAWRT_FIRSTBOOT_MARKER': str(marker),
            'DZAWRT_FIRSTBOOT_INSTALLER': str(installer),
            'DZAWRT_FIRSTBOOT_LOG': str(log),
            'DZAWRT_FIRSTBOOT_LOCK': str(lock),
            'DZAWRT_FIRSTBOOT_LOCK_WAIT': str(lock_wait),
            'DZAWRT_FIRSTBOOT_TIMEOUT': str(timeout_s),
            'DZAWRT_FIRSTBOOT_RETRY_WAIT': '0',
            'DZAWRT_FIRSTBOOT_RETRY_MAX': '1',
        })
        env.update(extra_env or {})
        script = (f'. {init_files[name]}; '
                  's=$(date +%s%N); start; e=$(date +%s%N); '
                  'echo START_MS=$(( (e - s) / 1000000 )); '
                  'pid=$!; wait $pid; echo WORKER_RC=$?')
        proc = subprocess.Popen(['sh', '-c', script], env=env,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        luci_ok = None
        if watch_luci:
            luci_ok = False
            while proc.poll() is None:
                if luci.answers():
                    luci_ok = True
                time.sleep(0.05)
        out, _ = proc.communicate(timeout=60)
        info = {}
        for line in out.splitlines():
            if '=' in line:
                k, _, v = line.partition('=')
                info[k.strip()] = v.strip()
        return info, luci_ok, out

    def write_installer(name, body):
        p = td / name
        p.write_text('#!/bin/sh\n' + body)
        p.chmod(0o755)
        return p

    reboot_results = []

    def reboot(n, keadaan, cond, detail):
        luci_ok = luci.answers()
        passed = bool(cond) and luci_ok
        reboot_results.append(passed)
        print(f'REBOOT {n}/10 [{keadaan}] LuCI={"menjawab" if luci_ok else "TIDAK menjawab"} '
              f'{detail} -> {"LULUS" if passed else "GAGAL"}')
        check(f'reboot {n}/10 {keadaan}', passed, detail)

    # --- 10 siklus reboot simulasi ---------------------------------
    # 1. Semua off, AdGuard belum wizard, redirect basi dari image lama.
    yaml_path.unlink(missing_ok=True)
    set_uci([f'127.0.0.1#{agh_port}'], '1')
    r, _ = run_guard('once')
    st = get_uci()
    reboot(1, 'semua off + AdGuard belum wizard + redirect basi',
           r.returncode == 1 and st['server'] == []
           and st['noresolv'] is None,
           f'guard rc={r.returncode} server={st["server"]} noresolv={st["noresolv"]} (DNS WAN normal)')

    # 2. Satu fitur on: installer package sukses.
    marker2 = td / 'r2/.installed'
    log2 = td / 'r2/install.log'
    inst2 = write_installer('inst-ok', 'echo terpasang\nexit 0\n')
    info, _, _ = run_init('packages', marker2, inst2, log2, td / 'lock2')
    reboot(2, 'satu on: installer package sukses',
           info.get('WORKER_RC') == '0' and marker2.exists()
           and int(info.get('START_MS', '9999')) < 1000,
           f'start={info.get("START_MS")}ms worker_rc={info.get("WORKER_RC")} penanda={"ada" if marker2.exists() else "tidak ada"}')

    # 3. Installer menggantung: LuCI tetap menjawab, timeout keras
    #    membunuh installer, penanda tidak ditulis.
    marker3 = td / 'r3/.installed'
    log3 = td / 'r3/install.log'
    attempts3 = td / 'r3-attempts'
    inst3 = write_installer(
        'inst-hang',
        f'echo percobaan >> {attempts3}\nexec sleep 30\n')
    info, luci_during, _ = run_init('apps', marker3, inst3, log3,
                                    td / 'lock3', timeout_s='1',
                                    watch_luci=True)
    reboot(3, 'installer menggantung',
           luci_during and info.get('WORKER_RC') == '124'
           and not marker3.exists()
           and int(info.get('START_MS', '9999')) < 1000
           and 'rc=124' in log3.read_text(),
           f'start={info.get("START_MS")}ms LuCI-saat-menggantung={luci_during} worker_rc={info.get("WORKER_RC")} penanda={"ada" if marker3.exists() else "tidak ada"}')

    # 4. Installer wwand gagal (apk gagal): exit jujur, tanpa penanda.
    wwand_dir = td / 'r4/wwand-packages'
    wwand_dir.mkdir(parents=True)
    (wwand_dir / 'wwand-1.9.0-r1.apk').write_bytes(b'x')
    fake_apk = bin_dir / 'apk'
    fake_apk.write_text('#!/bin/sh\necho "apk simulasi gagal"\nexit 7\n')
    fake_apk.chmod(0o755)
    wwand_script = td / 'dzawrt-firstboot-wwand'
    wwand_script.write_text(wwand_install)
    wwand_script.chmod(0o755)
    marker4 = wwand_dir / '.installed'
    log4 = td / 'r4/wwand-install.log'
    info, _, _ = run_init(
        'wwand', marker4, wwand_script, log4, td / 'lock4',
        extra_env={'PATH': f'{bin_dir}:{os.environ["PATH"]}',
                   'DZAWRT_WWAND_DIR': str(wwand_dir),
                   'DZAWRT_WWAND_LOG': str(log4),
                   'DZAWRT_INIT_DIR': str(td / 'r4/init.d')})
    reboot(4, 'installer wwand gagal',
           info.get('WORKER_RC') == '1' and not marker4.exists()
           and 'apk wwand rc=7' in log4.read_text()
           and 'Selesai rc=1' in log4.read_text(),
           f'worker_rc={info.get("WORKER_RC")} penanda={"ada" if marker4.exists() else "tidak ada"} log jujur rc=7/rc=1')

    # 5. flock terkunci proses lain: kembali berbatas, installer
    #    tidak jalan, penanda tidak ditulis.
    marker5 = td / 'r5/.installed'
    log5 = td / 'r5/install.log'
    ran5 = td / 'r5-ran'
    inst5 = write_installer('inst-locked', f'touch {ran5}\nexit 0\n')
    lock5 = td / 'lock5'
    holder = subprocess.Popen(['flock', str(lock5), 'sleep', '10'],
                              stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,
                              start_new_session=True)
    time.sleep(0.3)
    t0 = time.time()
    try:
        info, luci_during, _ = run_init('packages', marker5, inst5, log5,
                                        lock5, lock_wait='1',
                                        watch_luci=True)
    finally:
        try:
            os.killpg(holder.pid, 9)
        except OSError:
            pass
        holder.wait()
    elapsed5 = time.time() - t0
    reboot(5, 'flock terkunci',
           luci_during and info.get('WORKER_RC') == '75'
           and not marker5.exists() and not ran5.exists()
           and elapsed5 < 5 and 'rc=75' in log5.read_text(),
           f'kembali dalam {elapsed5:.1f}s worker_rc={info.get("WORKER_RC")} installer-tidak-jalan={not ran5.exists()} penanda=tidak ada')

    # 6. AdGuard belum wizard walau listener menjawab: tanpa YAML
    #    terkonfigurasi redirect tidak dipasang.
    server.start()
    yaml_path.unlink(missing_ok=True)
    set_uci([], None)
    r, _ = run_guard('once')
    st = get_uci()
    reboot(6, 'AdGuard belum wizard, listener menjawab',
           r.returncode == 1 and st['server'] == []
           and st['noresolv'] is None,
           f'guard rc={r.returncode} server={st["server"]} (DNS WAN normal)')

    # 7. Aktifkan fitur (wizard selesai) lalu reboot: redirect
    #    dipasang sesudah probe menjawab.
    yaml_path.write_text(
        'http:\n  address: 0.0.0.0:3000\nusers:\n  - name: admin\n'
        f'dns:\n  bind_hosts:\n    - 0.0.0.0\n  port: {agh_port}\n'
        '  upstream_dns:\n    - 8.8.8.8\n')
    dnsmasq_log.write_text('')
    r, _ = run_guard('once')
    st = get_uci()
    reboot(7, 'aktifkan AdGuard (wizard selesai) lalu reboot',
           r.returncode == 0
           and st['server'] == [f'127.0.0.1#{agh_port}']
           and st['noresolv'] == '1'
           and 'reload' in dnsmasq_log.read_text(),
           f'guard rc={r.returncode} server={st["server"]} noresolv={st["noresolv"]} dnsmasq reload')

    # 8. AdGuard aktif, reboot lagi: redirect dipertahankan,
    #    tanpa reload berulang.
    dnsmasq_log.write_text('')
    r, _ = run_guard('once')
    st = get_uci()
    reboot(8, 'AdGuard aktif, reboot lagi',
           r.returncode == 0
           and st['server'] == [f'127.0.0.1#{agh_port}']
           and st['noresolv'] == '1'
           and dnsmasq_log.read_text() == '',
           f'guard rc={r.returncode} server={st["server"]} reload-berulang=tidak')

    # 9. AdGuard mati lalu reboot: redirect basi dilepas bersih.
    server.stop()
    time.sleep(0.3)
    r, elapsed9 = run_guard('once')
    st = get_uci()
    reboot(9, 'AdGuard mati lalu reboot',
           r.returncode == 1 and st['server'] == []
           and st['noresolv'] is None and elapsed9 < 5,
           f'guard rc={r.returncode} dalam {elapsed9:.1f}s server={st["server"]} noresolv={st["noresolv"]} (DNS WAN normal)')

    # 10. Pulih semua: installer yang dulu gagal dicoba lagi dan
    #     sukses, AdGuard hidup lagi, redirect dipasang lagi.
    server.start()
    fake_apk.write_text('#!/bin/sh\necho "apk simulasi sukses"\nexit 0\n')
    fake_apk.chmod(0o755)
    wwand_init_dir = td / 'r4/init.d'
    wwand_init_dir.mkdir(parents=True, exist_ok=True)
    svc = wwand_init_dir / 'wwand'
    svc.write_text('#!/bin/sh\necho "wwand $1"\nexit 0\n')
    svc.chmod(0o755)
    info, _, _ = run_init(
        'wwand', marker4, wwand_script, log4, td / 'lock10',
        extra_env={'PATH': f'{bin_dir}:{os.environ["PATH"]}',
                   'DZAWRT_WWAND_DIR': str(wwand_dir),
                   'DZAWRT_WWAND_LOG': str(log4),
                   'DZAWRT_INIT_DIR': str(wwand_init_dir)})
    r, _ = run_guard('once')
    st = get_uci()
    reboot(10, 'pulih: installer retry sukses + AdGuard aktif lagi',
           info.get('WORKER_RC') == '0' and marker4.exists()
           and r.returncode == 0
           and st['server'] == [f'127.0.0.1#{agh_port}'],
           f'wwand worker_rc={info.get("WORKER_RC")} penanda=ada guard rc={r.returncode} server={st["server"]}')
    server.stop()

    check('10/10 siklus reboot simulasi lulus',
          len(reboot_results) == 10 and all(reboot_results),
          f'{sum(reboot_results)}/10')

    # --- Uji tambahan di luar siklus reboot -------------------------
    # fd lock tidak diwariskan: anak installer yang tetap hidup
    # sesudah installer selesai tidak mengunci lock berikutnya.
    marker_fd = td / 'fd/.installed'
    child_pid_file = td / 'fd-child.pid'
    inst_fd = write_installer(
        'inst-child',
        f'sleep 10 &\necho $! > {child_pid_file}\nexit 0\n')
    lock_fd = td / 'lock-fd'
    info, _, _ = run_init('apps', marker_fd, inst_fd, td / 'fd.log',
                          lock_fd)
    child_pid = int(child_pid_file.read_text().strip())
    try:
        t0 = time.time()
        r = subprocess.run(['flock', '-w', '1', '-o', str(lock_fd),
                            'true'], capture_output=True, timeout=10)
        check('fd lock tidak diwariskan anak installer menggantung',
              info.get('WORKER_RC') == '0' and marker_fd.exists()
              and r.returncode == 0 and time.time() - t0 < 2,
              f'lock bebas walau anak sleep masih hidup rc={r.returncode}')
    finally:
        try:
            os.kill(child_pid, 9)
        except OSError:
            pass

    # Installer apps gagal: exit jujur langsung dari script.
    apps_dir = td / 'apps-fail'
    apps_dir.mkdir()
    (apps_dir / 'luci-app-nikki-1.27.0-r1.apk').write_bytes(b'x')
    apps_script = td / 'dzawrt-firstboot-apps'
    apps_script.write_text(apps.INSTALL)
    apps_script.chmod(0o755)
    fake_apk.write_text('#!/bin/sh\nexit 9\n')
    fake_apk.chmod(0o755)
    env = dict(os.environ, PATH=f'{bin_dir}:{os.environ["PATH"]}',
               DZAWRT_APPS_DIR=str(apps_dir),
               DZAWRT_INIT_DIR=str(td / 'no-init.d'))
    r = subprocess.run(['sh', str(apps_script)], env=env,
                       capture_output=True, text=True, timeout=30)
    log_text = (apps_dir / 'install.log').read_text()
    check('installer apps gagal: exit 1 + log jujur',
          r.returncode == 1 and 'apk rc=9' in log_text
          and 'Selesai rc=1' in log_text, f'rc={r.returncode}')
    fake_apk.write_text('#!/bin/sh\nexit 0\n')
    fake_apk.chmod(0o755)
    r = subprocess.run(['sh', str(apps_script)], env=env,
                       capture_output=True, text=True, timeout=30)
    check('installer apps sukses: exit 0',
          r.returncode == 0
          and 'Selesai rc=0' in (apps_dir / 'install.log').read_text(),
          f'rc={r.returncode}')

    # YAML port DNS bukan port tujuan: redirect tidak dipasang
    # walau listener port tujuan menjawab.
    server.start()
    yaml_path.write_text(f'dns:\n  port: {agh_port + 1}\n')
    set_uci([], None)
    r, _ = run_guard('once')
    check('AdGuard YAML port lain: dnsmasq tidak diarahkan',
          r.returncode == 1 and get_uci()['server'] == [])

    # Listener terikat tetapi diam (menggantung): monitor memberi
    # toleransi terbatas lalu melepas redirect; probe berbatas.
    yaml_path.write_text(f'dns:\n  port: {agh_port}\n')
    set_uci([f'127.0.0.1#{agh_port}'], '1')
    server.mode = 'silent'
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(('127.0.0.1', agh_port))
    try:
        r, elapsed = run_guard('monitor', DZAWRT_AGH_MONITOR_CYCLES='2')
        kept = get_uci()['server'] == [f'127.0.0.1#{agh_port}']
        r, elapsed = run_guard('monitor', DZAWRT_AGH_MONITOR_CYCLES='1')
        st = get_uci()
        check('AdGuard menggantung: toleransi terbatas lalu lepas bersih',
              kept and st['server'] == [] and st['noresolv'] is None
              and elapsed < 5,
              f'siklus terakhir {elapsed:.1f}s server={st["server"]}')
    finally:
        udp.close()
        server.mode = 'respond'
        server.stop()

    # Overlay: guard hanya tertanam bila AdGuard dicentang.
    for picked, expect_guard in [('adguard', True), ('-', False)]:
        overlay = td / f'overlay-{picked}'
        overlay.mkdir()
        r = subprocess.run(
            [sys.executable, str(ROOT / 'scripts/inject-apps.py'),
             '--tanpa-modemdata', '25.12.7', str(overlay), picked],
            capture_output=True, text=True, timeout=60)
        guard_file = overlay / 'usr/libexec/dzawrt-adguard-dns-guard'
        link = overlay / 'etc/rc.d/S18dzawrt-adguard-dns-guard'
        check(f'overlay pilihan {picked}: penjaga DNS '
              f'{"tertanam S18" if expect_guard else "tidak tertanam"}',
              r.returncode == 0
              and guard_file.exists() == expect_guard
              and link.is_symlink() == expect_guard,
              r.stdout.strip().splitlines()[-1] if r.stdout else r.stderr)

    # Retry boot yang sama: gagal dua kali (internet belum ada),
    # percobaan ketiga sukses tanpa reboot.
    marker_r = td / 'retry/.installed'
    count_r = td / 'retry-count'
    inst_r = write_installer('inst-retry',
        f'n=$(cat {count_r} 2>/dev/null || echo 0); n=$((n+1)); '
        f'echo $n > {count_r}; [ $n -ge 3 ]\n')
    info, _, _ = run_init('apps', marker_r, inst_r, td / 'retry.log',
                          td / 'lock-retry',
                          extra_env={'DZAWRT_FIRSTBOOT_RETRY_MAX': '30'})
    check('installer retry di boot yang sama sampai sukses',
          info.get('WORKER_RC') == '0' and marker_r.exists()
          and count_r.read_text().strip() == '3',
          f"percobaan={count_r.read_text().strip()}")

print(f'{sum(ok)}/{len(ok)} lulus')
sys.exit(0 if all(ok) else 1)
