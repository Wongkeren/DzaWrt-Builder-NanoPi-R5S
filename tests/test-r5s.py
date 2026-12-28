#!/usr/bin/env python3
"""Uji sandbox builder R5S tanpa jaringan/build penuh."""
import hashlib, importlib.util, os, pathlib, re, subprocess, sys

root = pathlib.Path(__file__).resolve().parents[1]
ok = []


def check(name, cond):
    ok.append(bool(cond))
    print(('LULUS' if cond else 'GAGAL'), name)


def run(cmd, env=None):
    e = {k: v for k, v in os.environ.items()
         if k not in ('NIKKI', 'OPENCLASH', 'TOMATO', 'ADGUARD',
                      'JARVISWRT', 'PANEL_DZAWRT', 'OPTIMASI_STARLINK',
                      'DZAWRT_PACKAGES')}
    e.update(env or {})
    return subprocess.run(cmd, capture_output=True, text=True, env=e)


for f in ['scripts/build-r5s.sh', 'scripts/inject-packages.py',
          'scripts/inject-apps.py', 'scripts/make-notes.sh',
          'scripts/modem-packages.sh', 'scripts/wwand-firstboot.sh',
          'scripts/publish-latest.sh', 'workflow-siap/builder-nanopi-r5s.yml',
          'files/etc/uci-defaults/99-dzawrt-r5s', 'README.md',
          'DESKRIPSI-GITHUB.txt']:
    check(f'ada {f}', (root / f).exists())

for sh in ['scripts/build-r5s.sh', 'scripts/make-notes.sh',
           'scripts/modem-packages.sh', 'scripts/publish-latest.sh']:
    check(f'sintaks bash {sh}',
          run(['bash', '-n', str(root / sh)]).returncode == 0)
check('sintaks sh overlay', run(
    ['sh', '-n', str(root / 'files/etc/uci-defaults/99-dzawrt-r5s')]).returncode == 0)
_uc=(root/'files/etc/uci-defaults/99-dzawrt-r5s').read_text()
check('custom boot lengkap NanoPi', all(x in _uc for x in ["hostname='Dza-Wrt'","Asia/Jakarta","id.pool.ntp.org",'/etc/banner','12d1:15c1','413c:81d7','passwd root','luci-static/material',"metric='20'",'tether_usb0',"dhcp.lan.authoritative='1'"]))
check('LAN R5S eth1/eth2 tidak jadi tethering DHCP client',
      'delete network.tether_eth1' in _uc
      and "device='eth1'" not in _uc and 'for DEV in usb0 eth1' not in _uc)
for py in ['scripts/inject-packages.py', 'scripts/inject-apps.py']:
    check(f'sintaks python {py}', run(
        [sys.executable, '-m', 'py_compile', str(root / py)]).returncode == 0)

# --- Workflow: pilihan sama builder STB ---
wf = (root / 'workflow-siap/builder-nanopi-r5s.yml').read_text()
for kata in ['sumber:', 'rootfs_mib:', 'manajer_modem:', 'workflow_dispatch',
             'official-24.10.8', 'official-25.12.7', 'immortal-24.10.7',
             'patch terbaru terdeteksi otomatis saat Run',
             'immortal-25.12.2', 'Nikki (24 .ipk, 25 .apk)',
             'OpenClash (24 .ipk, 25 .apk)',
             'publish-latest.sh']:
    check(f'workflow berisi {kata}', kata in wf)
check('workflow manajer_modem bawaan wwand',
      re.search(r'manajer_modem:.*?default: wwand', wf, re.S) is not None)
for app in ['nikki', 'openclash', 'tomato', 'adguard', 'jarviswrt',
            'optimasi_starlink']:
    check(f'workflow {app} boolean bawaan false',
          re.search(rf'\n      {app}:\n.*?type: boolean\n.*?default: false',
                    wf, re.S) is not None)
    check(f'workflow env {app.upper()} diteruskan',
          f"{app.upper()}: '${{{{ inputs.{app} }}}}'" in wf)
check('workflow panel_dzawrt boolean bawaan true',
      re.search(r'\n      panel_dzawrt:\n.*?type: boolean\n.*?default: true',
                wf, re.S) is not None)
check('workflow env PANEL_DZAWRT diteruskan',
      "PANEL_DZAWRT: '${{ inputs.panel_dzawrt }}'" in wf)
check('release terpisah per profil+sumber+versi persis hasil deteksi',
      'V="$(cat dist/version.txt)"' in wf
      and 'nanopi-r5s-${{ inputs.profil }}-$V' in wf
      and "name: 'nanopi-r5s-${{ inputs.profil }}-${{ inputs.sumber }}'" in wf)
try:
    import yaml
    doc = yaml.safe_load(wf)
    inputs = doc[True]['workflow_dispatch']['inputs']
    check('workflow YAML valid + bawaan persis',
          inputs['manajer_modem']['default'] == 'wwand'
          and inputs['panel_dzawrt']['default'] is True
          and inputs['nikki']['default'] is False
          and inputs['optimasi_starlink']['default'] is False)
except ImportError:
    print('LEWAT parse YAML (pyyaml tidak ada)')

# --- Vendor modemdata selalu, terpaku SHA256 ---
vendor = root / 'files/root/dzawrt-apps-vendor'
pins = {
    'modemdata-20261017-r1.apk':
        'e1b0313ff57fe362b301fce26370c9149025b9837d52995e15eaa5bec7d0bc00',
    'luci-app-modemdata-1.0.32-r20260709.apk':
        '9842b779b2218d6a73dde70bbd4569d98fc3047ba139c951b8c374edc93d8132',
}
check('vendor modemdata tepat 2 apk',
      sorted(p.name[:-4] for p in vendor.glob('*.apk.b64')) == sorted(pins))
for name, sha in pins.items():
    import base64 as _b64
    _f = vendor / (name + '.b64')
    data = _b64.b64decode(''.join(_f.read_text().split())) if _f.exists() else b''
    check(f'vendor {name} sha256 terpaku',
          hashlib.sha256(data).hexdigest() == sha)

# --- Dry-run pilihan tanpa jaringan ---
build = ['bash', str(root / 'scripts/build-r5s.sh'), '--dry-run']
r = run(build + ['official-25.12.7', '1024', 'wwand'])
check('dry-run bawaan 25 wwand lulus', r.returncode == 0)
check('dry-run bawaan modemdata selalu + panel saja',
      'modemdata=selalu' in r.stdout and 'panel_dzawrt=on' in r.stdout
      and 'nikki=off' in r.stdout and 'dzawrt' in r.stdout)
check('dry-run bawaan deps modemdata, tanpa deps aplikasi mati',
      'sms-tool' in r.stdout and 'adguardhome' not in r.stdout
      and 'ruby-yaml' not in r.stdout)
check('dry-run tanpa jaringan dinyatakan', 'tanpa jaringan' in r.stdout)

r = run(build + ['official-25.12.7', '2048', 'modemmanager',
                 'nikki=true', 'openclash=true', 'tomato=true',
                 'adguard=true', 'jarviswrt=true',
                 'optimasi_starlink=true',
                 'panel_dzawrt=true'])
check('dry-run semua aplikasi on lulus', r.returncode == 0)
for kata in ['luci-app-nikki-1.27.0-r1.apk',
             'bc4290bdb532b5020f81e6d16f1ebd07d2e55b81ee00d24829d156a0b8cf7379',
             'nikki-2026.12.12-r1.apk', 'mihomo-meta-1.19.35.apk',
             'luci-app-openclash-0.48.002.apk',
             'mihomo-linux-arm64-v1.19.36.gz',
             'luci-app-tomato-tunnel_1.9.2_aarch64_generic.apk',
             'tomato-tunnel-xray_26.11.9_aarch64_generic.apk',
             'adguardhome', 'luci-app-adguardhome',
             'dzawrt,jarviswrt,optimasi_starlink',
             'optimasi-starlink,luci-app-optimasi-starlink',
             'modemdata-20261017-r1.apk']:
    check(f'dry-run semua on berisi {kata[:44]}', kata in r.stdout)
pkgs_line = next((l for l in r.stdout.splitlines()
                  if l.startswith('PACKAGES')), '')
for dep in ['yq', 'kmod-dummy', 'kmod-nft-socket', 'ruby-yaml',
            'luci-compat', 'unzip', 'kmod-tun', 'adguardhome',
            'luci-app-adguardhome', 'tailscale', 'sms-tool',
            'nftables', 'dnsmasq-full',
            'modemmanager']:
    check(f'deps ImageBuilder semua on: {dep}', dep in pkgs_line.split())
check('deps khusus aplikasi terhapus tidak masuk',
      not ({'px5g', 'libustream-mbedtls'} & set(pkgs_line.split())))
check('https-dns-proxy tidak ada di rencana package',
      'https-dns-proxy' not in pkgs_line.split())
check('deps tanpa duplikat',
      len(pkgs_line.split()[2:]) == len(set(pkgs_line.split()[2:])))
_tok = pkgs_line.split()[2:]
check('konflik dnsmasq/ip dibuang, manajer tunggal',
      'dnsmasq-full' in _tok and '-dnsmasq' in _tok
      and 'dnsmasq' not in _tok and 'ip-full' in _tok
      and '-ip-tiny' in _tok and '-ip-bridge' in _tok
      and 'ip-tiny' not in _tok and 'ip-bridge' not in _tok
      and not ({'modemmanager', 'luci-proto-modemmanager'} & set(_tok)
               and {'ucode-mod-struct', 'kmod-rmnet'} & set(_tok)))

r = run(build + ['official-25.12.7', '1024', 'wwand', 'panel_dzawrt=false'])
check('dry-run semua package mati tidak unduh package',
      r.returncode == 0 and 'tidak unduh apa pun' in r.stdout
      and 'RENCANA unduh' not in r.stdout)
check('dry-run semua mati modemdata tetap direncanakan',
      'RENCANA salin [modemdata]' in r.stdout)

r = run(build + ['immortal-25.12.2', '512', 'wwand'],
        env={'NIKKI': 'true', 'ADGUARD': 'on', 'PANEL_DZAWRT': 'false',
        'OPTIMASI_STARLINK': 'true'})
check('dry-run pilihan dari env dihormati',
      r.returncode == 0 and 'nikki=on' in r.stdout
      and 'adguard=on' in r.stdout and 'panel_dzawrt=off' in r.stdout
      and 'optimasi_starlink=on' in r.stdout
      and 'optimasi-starlink,luci-app-optimasi-starlink' in r.stdout
      and 'luci-app-nikki' in r.stdout)

# --- Cabang 24 ---
r = run(build + ['--dry-run', 'official-24.10.8', '1024', 'wwand'])
check('cabang 24 umum wwand otomatis modemmanager', r.returncode == 0
      and 'otomatis pakai modemmanager' in r.stderr and 'modemmanager' in r.stdout)
r = run(build + ['--dry-run', 'official-24.10.8', '1024', 'modemmanager', 'nikki=true', 'openclash=true'])
check('cabang 24 nikki/openclash .ipk direncanakan',
      r.returncode == 0 and 'nikki_aarch64_generic-openwrt-24.10.tar.gz' in r.stdout
      and 'luci-app-openclash_0.48.002_all.ipk' in r.stdout
      and 'modemdata hanya .apk' in r.stdout + r.stderr)
lama = 'immortal-%d.05.7' % 23
r = run(build + ['--dry-run', lama, '1024', 'modemmanager'])
check('cabang lama ditolak jelas', r.returncode != 0
      and 'tidak dikenal' in r.stdout + r.stderr)
check('workflow tanpa cabang lama', ('%d.05' % 23) not in wf)

# ttyd + menu LuCI Terminal: semua profil dan cabang.
for _args in [['official-25.12.7', '1024', 'wwand'],
              ['official-24.10.8', '1024', 'modemmanager'],
              ['official-25.12.7', '2048', 'wwand', 'profil=starlink'],
              ['official-24.10.8', '2048', 'modemmanager', 'profil=starlink']]:
    r = run(build + ['--dry-run'] + _args)
    _line = next((l for l in r.stdout.splitlines()
                  if l.startswith('PACKAGES')), '')
    check('ttyd+luci-app-ttyd di PACKAGES ' + ' '.join(_args),
          r.returncode == 0 and 'ttyd' in _line.split()
          and 'luci-app-ttyd' in _line.split())
# Attended Sysupgrade: semua profil dan cabang.
for _args in [['official-25.12.7', '1024', 'wwand'],
              ['official-24.10.8', '1024', 'modemmanager'],
              ['official-25.12.7', '2048', 'wwand', 'profil=starlink'],
              ['official-24.10.8', '2048', 'modemmanager', 'profil=starlink']]:
    r = run(build + ['--dry-run'] + _args)
    _line = next((l for l in r.stdout.splitlines()
                  if l.startswith('PACKAGES')), '')
    check('luci-app-attendedsysupgrade di PACKAGES ' + ' '.join(_args),
          r.returncode == 0
          and 'luci-app-attendedsysupgrade' in _line.split())
_uci = (root / 'files/etc/uci-defaults/99-dzawrt-r5s').read_text()
check('ttyd boot pertama hanya LAN + login root',
      "ttyd.@ttyd[0].interface='@lan'" in _uci
      and "ttyd.@ttyd[0].command='/bin/login'" in _uci
      and '/etc/init.d/ttyd enable' in _uci)

# --- inject-apps/inject-packages langsung ---
r = run([sys.executable, str(root / 'scripts/inject-apps.py'),
         '--dry-run', '25.12.7', '/tmp/overlay-uji', '-'])
check('inject-apps semua off hanya modemdata',
      r.returncode == 0 and 'RENCANA unduh' not in r.stdout
      and r.stdout.count('RENCANA salin [modemdata]') == 2)
r = run([sys.executable, str(root / 'scripts/inject-packages.py'),
         '--dry-run', '25.12.7', '/tmp/overlay-uji', '-'])
check('inject-packages semua off tidak unduh',
      r.returncode == 0 and 'tidak unduh apa pun' in r.stdout)
r = run([sys.executable, str(root / 'scripts/inject-packages.py'),
         '--dry-run', '24.10.8', '/tmp/overlay-uji', 'jarviswrt'])
check('inject-packages filter jarviswrt saja',
      r.returncode == 0
      and 'jarviswrt' in r.stdout.split('->')[1].split(', format')[0]
      and 'dzawrt' not in r.stdout.split('->')[1].split(', format')[0])
r = run([sys.executable, str(root / 'scripts/inject-packages.py'),
         '--dry-run', '25.12.7', '/tmp/overlay-uji', 'optimasi_starlink'])
check('inject-packages filter optimasi_starlink saja',
      r.returncode == 0
      and 'optimasi-starlink,luci-app-optimasi-starlink'
          in r.stdout.split('->')[1].split(', format')[0]
      and 'dzawrt' not in r.stdout.split('->')[1].split(', format')[0])
_spec = importlib.util.spec_from_file_location(
    'inject_packages', root / 'scripts/inject-packages.py')
_pkg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pkg)
check('boot pertama backend optimasi executable+objek ubus',
      'chmod 755 /usr/libexec/rpcd/optimasi-starlink' in _pkg.INSTALL
      and '[ -x /usr/libexec/rpcd/optimasi-starlink ]' in _pkg.INSTALL
      and 'ubus list optimasi-starlink' in _pkg.INSTALL
      and '/etc/init.d/rpcd restart' not in _pkg.INSTALL
      and '/etc/init.d/rpcd reload' in _pkg.INSTALL
      and _pkg.INSTALL.index("'optimasi-starlink-*'")
          < _pkg.INSTALL.index("'luci-app-optimasi-starlink-*'"))
check('boot pertama verifikasi backend panel+jarviswrt',
      '[ -x /usr/bin/dzawrt ]' in _pkg.INSTALL
      and 'VERIFIKASI GAGAL: panel dzawrt' in _pkg.INSTALL
      and _pkg.CHOICES['optimasi_starlink']
          == ('optimasi-starlink', 'luci-app-optimasi-starlink')
      and _pkg.DEFAULTS['optimasi_starlink'] == 'false')

import tempfile
with tempfile.TemporaryDirectory() as td:
    ov = pathlib.Path(td) / 'files'
    (ov / 'root/dzawrt-apps-vendor').mkdir(parents=True)
    r = run([sys.executable, str(root / 'scripts/inject-apps.py'),
             '25.12.7', str(ov), 'adguard'])
    check('inject-apps nyata adguard: modemdata tersalin, tanpa unduh',
          r.returncode == 0
          and sorted(p.name for p in (ov / 'root/dzawrt-apps').glob('*.apk'))
          == sorted(pins)
          and (ov / 'usr/libexec/dzawrt-firstboot-apps').exists()
          and (ov / 'etc/rc.d/S99dzawrt-firstboot-apps').is_symlink()
          and not (ov / 'etc/uci-defaults/99-zz-dzawrt-apps').exists()
          and (ov / 'etc/uci-defaults/97-dzawrt-adguard').exists()
          and (ov / 'usr/libexec/dzawrt-adguard-dns-guard').exists()
          and (ov / 'etc/rc.d/S18dzawrt-adguard-dns-guard').is_symlink()
          and not (ov / 'root/dzawrt-apps-vendor').exists())
    r = run([sys.executable, str(root / 'scripts/inject-packages.py'),
             '25.12.7', str(ov), '-'])
    check('inject-packages nyata semua off: tidak ada berkas package',
          r.returncode == 0
          and not (ov / 'root/dzawrt-packages').exists())

spec = importlib.util.spec_from_file_location(
    'inject_apps', root / 'scripts/inject-apps.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
ipk = mod.plan('24.10.8', ['tomato'])
check('rencana tomato ipk cabang 24 terpaku',
      [i[1] for i in ipk] == [
          'luci-app-tomato-tunnel_1.9.2_aarch64_generic.ipk',
          'tomato-tunnel-xray_26.11.9_aarch64_generic.ipk']
      and ipk[0][3].startswith('97bfe845'))
check('boot pertama core openclash ke clash_meta',
      'DZAWRT_OPENCLASH_CORE_DIR:-/etc/openclash/core' in mod.INSTALL
      and 'clash_meta' in mod.INSTALL
      and 'apk add --allow-untrusted --force-non-repository "$f"' in mod.INSTALL
      and 'opkg install "$f"' in mod.INSTALL
      and 'exit "$rc"' in mod.INSTALL)
check('uci-defaults adguard tidak mengarahkan dnsmasq sebelum wizard',
      '127.0.0.1#5353' in mod.ADGUARD_DEFAULTS
      and 'add_list' not in mod.ADGUARD_DEFAULTS
      and "noresolv='1'" not in mod.ADGUARD_DEFAULTS
      and 'dzawrt-adguard-dns-guard' in mod.ADGUARD_GUARD_INIT
      and 'START=18' in mod.ADGUARD_GUARD_INIT)

# --- Notes: hanya pembaruan perangkat, format tetap ---
# Judul perangkat+profil+versi, What's new (Inggris), Pembaruan
# (Indonesia, isi sama), pilihan centang persis, SHA256SUMS.
# Tanpa kelemahan/kelebihan/belum teruji/peringatan, tanpa tautan
# unduhan di badan, tanpa baris dobel.
pilihan = ('profil=umum,nikki=on,openclash=off,tomato=off,adguard=on,'
           'jarviswrt=off,panel_dzawrt=on,optimasi_starlink=on,'
           'tinyfilemanager=on,alat_tambahan=off,modemdata=selalu-25')
notes = run(['bash', str(root / 'scripts/make-notes.sh'), 'official',
             '25.12.7', '25.12.7', '2048', 'wwand', pilihan]).stdout
for kata in ['# NanoPi R5S umum — OpenWrt Official 25.12.7',
             "## What's new", 'Bundled apps:', 'Latest public patch',
             '## Pembaruan', 'Aplikasi tertanam:',
             'Patch publik terbaru',
             '## Selected options / Pilihan terpilih',
             '- Profile / Profil: umum',
             '- Source / Sumber: OpenWrt Official 25.12.7',
             '- Rootfs: 2048 MiB',
             '- Modem manager / Manajer modem: wwand',
             '- modemdata: selalu-25',
             '- [x] Nikki (`nikki`)', '- [ ] OpenClash (`openclash`)',
             '- [x] AdGuard Home (`adguard`)',
             '- [ ] JarvisWrt (`jarviswrt`)',
             '- [x] Panel DzaWrt (`panel_dzawrt`)',
             '- [x] Optimasi Starlink (`optimasi_starlink`)',
             '- [x] Tiny File Manager + PHP (`tinyfilemanager`)',
             '(`alat_tambahan`)', '## SHA256SUMS', '`SHA256SUMS.txt`']:
    check(f'notes pilihan berisi {kata[:44]}', kata in notes)
check('notes alat tambahan tidak dicentang persis',
      '- [ ] Extra tools' in notes)
notes2 = run(['bash', str(root / 'scripts/make-notes.sh'), 'immortal',
              '25.12.2', '25.12.7', '512', 'modemmanager',
              'profil=umum,nikki=off,openclash=on,tomato=on,adguard=off,'
              'jarviswrt=on,panel_dzawrt=off,optimasi_starlink=off,'
              'tinyfilemanager=off,alat_tambahan=on,'
              'modemdata=selalu-25']).stdout
check('notes pilihan lain berubah sesuai isi',
      '# NanoPi R5S umum — ImmortalWrt 25.12.2' in notes2
      and '- Rootfs: 512 MiB' in notes2
      and '- [x] OpenClash (`openclash`)' in notes2
      and '- [x] Tomato Tunnel + xray (`tomato`)' in notes2
      and '- [x] JarvisWrt (`jarviswrt`)' in notes2
      and '- [ ] Panel DzaWrt (`panel_dzawrt`)' in notes2
      and '- Modem manager / Manajer modem: ModemManager' in notes2)
notes3 = run(['bash', str(root / 'scripts/make-notes.sh'), 'official',
              '25.12.7', '25.12.7', '2048', 'tanpa-modem',
              'profil=starlink,nikki=off,openclash=off,tomato=off,'
              'adguard=on,jarviswrt=off,panel_dzawrt=on,'
              'optimasi_starlink=on,tinyfilemanager=off,'
              'alat_tambahan=off,modemdata=off']).stdout
check('notes starlink centang persis tanpa modem',
      '# NanoPi R5S starlink — OpenWrt Official 25.12.7' in notes3
      and '- Modem manager / Manajer modem: none (Starlink profile)'
          in notes3
      and '- modemdata: off' in notes3
      and 'none (Starlink profile)' in notes3)
for nama_notes, teks_notes in [('notes', notes), ('notes2', notes2),
                               ('notes3', notes3)]:
    rendah = teks_notes.lower()
    for kata in ['kelemahan', 'weakness', 'kelebihan', 'belum teruji',
                 'untested', 'peringatan', 'warning', 'download',
                 'http://', 'https://', 'releases/tag']:
        check(f'{nama_notes} tanpa {kata}', kata not in rendah)
    baris = [b for b in teks_notes.splitlines() if b.strip()]
    check(f'{nama_notes} tanpa baris dobel', len(baris) == len(set(baris)))
    check(f'{nama_notes} urutan bagian persis',
          teks_notes.index("## What's new")
          < teks_notes.index('## Pembaruan')
          < teks_notes.index('## Selected options')
          < teks_notes.index('## SHA256SUMS'))

# --- README + deskripsi awal mencerminkan pilihan ---
readme = (root / 'README.md').read_text()
deskripsi = (root / 'DESKRIPSI-GITHUB.txt').read_text()
for kata in ['sumber', 'manajer_modem', 'rootfs_mib', 'nikki', 'openclash',
             'tomato', 'adguard', 'jarviswrt', 'optimasi_starlink',
             'panel_dzawrt', 'modemdata tertanam pada cabang 25', 'root/root',
             'WAJIB ganti']:
    check(f'README awal berisi {kata}', kata in readme)
    check(f'DESKRIPSI berisi {kata}', kata in deskripsi)

lama = '%d.05' % 23
for nama, teks in [('README', readme), ('DESKRIPSI', deskripsi),
                   ('notes', notes), ('notes2', notes2), ('workflow', wf)]:
    check(f'{nama} tanpa cabang lama', lama not in teks and ('%d/24' % 23) not in teks)
check('README hanya cabang 24 dan 25',
      'cabang 24 dan 25 saja' in readme
      and 'official-24.10.8' in readme and 'official-25.12.7' in readme
      and 'immortal-25.12.2' in readme)
check('DESKRIPSI hanya cabang 24 dan 25',
      'cabang 24 dan 25 saja' in deskripsi
      and 'nikki/openclash (24 .ipk, 25 .apk)' in deskripsi)
check('notes menyebut versi build ini persis saja',
      'OpenWrt Official 25.12.7' in notes
      and '24.10.8' not in notes and 'ImmortalWrt' not in notes)

# --- Tanpa nama pribadi / merek asisten di berkas publik ---
publik = ''
for p in root.rglob('*'):
    if (p.is_file() and '.work' not in p.parts and 'dist' not in p.parts
            and 'tests' not in p.parts
            and p.suffix in ('.md', '.txt', '.yml', '.sh', '.py', '')):
        publik += p.read_text(errors='ignore')
for kata in ['Farid', 'Muse']:
    check(f'tanpa kata {kata}', kata not in publik)
check('tanpa kata AI berdiri sendiri',
      re.search(r'\bAI\b', publik) is None)
check('tanpa nama lama penyaring di berkas publik',
      ('dza' + 'parental') not in publik.lower())

ww = run(['bash', str(root / 'scripts/modem-packages.sh'), 'wwand']).stdout
mm = run(['bash', str(root / 'scripts/modem-packages.sh'),
          'modemmanager']).stdout
check('wwand tanpa modemmanager', 'modemmanager' not in ww
      and 'kmod-rmnet' in ww)
check('modemmanager tanpa wwand deps', 'modemmanager' in mm
      and 'kmod-rmnet' not in mm)
check('wwand apk tertanam',
      len(list((root / 'files/root/wwand-packages').glob('*.apk.b64'))) == 7)

# Profil starlink mengikuti centang persis: tidak dicentang = package
# benar-benar tidak masuk, dicentang (termasuk nikki/openclash/tomato)
# = masuk. Starlink hanya berarti tanpa manajer modem/modemdata.
r = run(build + ['official-25.12.7', '2048', 'wwand', 'profil=starlink',
                 'nikki=false', 'openclash=false', 'tomato=false',
                 'adguard=false', 'jarviswrt=false', 'panel_dzawrt=false',
                 'optimasi_starlink=false'])
_pk = next((l for l in r.stdout.splitlines() if l.startswith('PACKAGES')), '')
check('starlink semua off: tanpa panel/jarviswrt/optimasi/adguard', r.returncode == 0
      and 'adguard=off' in r.stdout and 'jarviswrt=off' in r.stdout
      and 'panel_dzawrt=off' in r.stdout and 'optimasi_starlink=off' in r.stdout
      and 'Package DzaWrt terpilih: (tidak ada)' in r.stdout
      and 'Aplikasi terpilih: (tidak ada)' in r.stdout
      and 'adguardhome' not in _pk.split() and 'tailscale' not in _pk.split()
      and 'sqm-scripts' not in _pk.split() and 'modemdata=off' in r.stdout
      and 'kmod-usb-net-rndis' in _pk.split()
      and 'kmod-usb-net-cdc-ether' in _pk.split()
      and 'kmod-usb-net-qmi-wwan' not in r.stdout
      and 'modemmanager' not in r.stdout and 'sms-tool' not in r.stdout)
r = run(build + ['official-25.12.7', '2048', 'wwand', 'profil=starlink',
                 'adguard=true', 'panel_dzawrt=false'])
_pk = next((l for l in r.stdout.splitlines() if l.startswith('PACKAGES')), '')
check('starlink hanya adguard on: hanya adguard yang masuk', r.returncode == 0
      and 'adguard=on' in r.stdout and 'jarviswrt=off' in r.stdout
      and 'panel_dzawrt=off' in r.stdout and 'optimasi_starlink=off' in r.stdout
      and 'Aplikasi terpilih: adguard' in r.stdout
      and 'Package DzaWrt terpilih: (tidak ada)' in r.stdout
      and 'adguardhome' in _pk.split() and 'luci-app-adguardhome' in _pk.split()
      and 'tailscale' not in _pk.split() and 'sqm-scripts' not in _pk.split())
r = run(build + ['official-25.12.7', '1024', 'wwand', 'panel_dzawrt=false'])
check('umum panel off: panel tidak masuk', r.returncode == 0
      and 'panel_dzawrt=off' in r.stdout
      and 'Package DzaWrt terpilih: (tidak ada)' in r.stdout)
r = run(build + ['official-24.10.8', '1024', 'wwand', 'profil=starlink', 'nikki=true', 'openclash=true', 'tomato=true', 'adguard=true', 'jarviswrt=true', 'optimasi_starlink=true'])
check('profil starlink centang aplikasi tetap masuk, tanpa modem', r.returncode == 0
      and 'profil=starlink' in r.stdout and 'adguard=on' in r.stdout
      and 'jarviswrt=on' in r.stdout and 'optimasi_starlink=on' in r.stdout
      and 'nikki=on' in r.stdout and 'openclash=on' in r.stdout
      and 'tomato=on' in r.stdout and 'modemdata=off' in r.stdout
      and 'tailscale' in r.stdout and 'adguardhome' in r.stdout
      and 'kmod-usb-net-qmi-wwan' not in r.stdout
      and 'modemmanager' not in r.stdout and 'sms-tool' not in r.stdout)
check('starlink abaikan modem total', 'manajer modem: tanpa-modem' in r.stdout
      and 'wwand' not in r.stdout.split('PACKAGES ImageBuilder:')[1].splitlines()[0])
# AdGuard cabang 24: feed resmi tidak punya luci-app-adguardhome, jadi
# PACKAGES hanya inti adguardhome + LuCI DzaWrt 1.0.2-r1 vendor tertanam.
r24 = run(build + ['official-24.10.8', '2048', 'wwand', 'profil=starlink', 'adguard=true'])
_pk24 = next((l for l in r24.stdout.splitlines()
              if l.startswith('PACKAGES')), '')
check('adguard 24 starlink: inti saja di PACKAGES, tanpa luci resmi',
      r24.returncode == 0 and 'adguardhome' in _pk24.split()
      and 'luci-app-adguardhome' not in _pk24.split())
check('adguard 24: LuCI DzaWrt 1.0.2-r1 vendor direncanakan',
      'luci-app-adguardhome_1.0.2-r1_all.ipk' in r24.stdout
      and '3aaccaff475d5db5c0d5c27e5e8243e9790282a3f6b553b695365d7cff09025c'
      in r24.stdout)
r25 = run(build + ['official-25.12.7', '2048', 'wwand', 'profil=starlink', 'adguard=true'])
_pk25 = next((l for l in r25.stdout.splitlines()
              if l.startswith('PACKAGES')), '')
check('adguard 25 starlink: luci resmi tetap di PACKAGES',
      r25.returncode == 0 and 'luci-app-adguardhome' in _pk25.split()
      and 'luci-app-adguardhome_1.0.2-r1_all.ipk' not in r25.stdout)
roff = run(build + ['official-24.10.8', '1024', 'modemmanager'])
check('adguard off 24 bersih', roff.returncode == 0
      and 'adguardhome' not in roff.stdout
      and 'luci-app-adguardhome_1.0.2-r1_all.ipk' not in roff.stdout)
r2 = run(build + ['immortal-24.10.7', '1024', 'wwand', 'profil=starlink'])
check('starlink wwand 24 immortal tidak gagal', r2.returncode == 0
      and 'tanpa-modem' in r2.stdout and 'PERINGATAN: wwand' not in r2.stderr)
check('workflow profil umum/starlink', 'profil:' in wf and 'options: [umum, starlink]' in wf
      and 'profil starlink abaikan saja' in wf)
# TinyFM: mode executable dipaksa (checkout 644 semua).
_tiny = (root / 'scripts/inject-tinyfm.py').read_text()
check('tinyfm mode executable dipaksa',
      'EXECUTABLE' in _tiny and '0o755 if rel in EXECUTABLE' in _tiny
      and 'path.stat().st_mode' not in _tiny)
import tempfile
with tempfile.TemporaryDirectory() as _td:
    _r = run([sys.executable, str(root / 'scripts/inject-tinyfm.py'), _td])
    check('tinyfm gerbang lulus overlay kosong', _r.returncode == 0
          and os.access(pathlib.Path(_td) / 'etc/init.d/tinyfilemanager',
                        os.X_OK))
    # Regresi daftar file blank: php.ini wajib dipatch boot pertama
    # (memory_limit bawaan 8M) dan symlink rootfs wajib ke /.
    _phpini = pathlib.Path(_td) / 'etc/uci-defaults/98-tinyfilemanager-phpini'
    _link = pathlib.Path(_td) / 'www/tinyfilemanager/rootfs'
    check('tinyfm php.ini dipatch anti-blank',
          _phpini.is_file() and os.access(_phpini, os.X_OK)
          and 'memory_limit = 16M' in _phpini.read_text()
          and 'post_max_size = 5G' in _phpini.read_text()
          and 'upload_max_filesize = 2G' in _phpini.read_text())
    check('tinyfm symlink rootfs ke root',
          _link.is_symlink() and _link.readlink().as_posix() == '/'
          and _link.is_dir() and len(os.listdir(_link)) > 0)
    # Regresi blank server-side: root_path langsung '/.' (bukan symlink
    # rootfs, bukan '/' yang dipangkas rtrim jadi kosong), scandir tanpa
    # gerbang is_readable, session/log php.ini eksplisit.
    _init = (pathlib.Path(_td) / 'etc/init.d/tinyfilemanager').read_text()
    _idx = (pathlib.Path(_td) /
            'www/tinyfilemanager/index.php').read_bytes()
    check('tinyfm root_path langsung dot',
          r"\1 '/.';" in _init and 'DOCUMENT_ROOT' not in _init)
    check('tinyfm scandir tanpa gerbang is_readable',
          b'TinyFM scandir gagal' in _idx
          and b'is_readable($path)' not in _idx)
    check('tinyfm auth mati bawaan',
          "option use_auth '0'" in (pathlib.Path(_td) /
          'etc/config/tinyfilemanager').read_text())
    check('tinyfm baris file cast aman dan cache translasi',
          b'(int) @filemtime' in _idx and b'(int) @fileperms' in _idx
          and b'static $cache' in _idx and b'TinyFM fatal' in _idx)
    check('tinyfm php.ini session dan log',
          'session.save_path' in _phpini.read_text()
          and 'error_log = /tmp/php-error.log' in _phpini.read_text())
    # Render nyata bila php tersedia: config use_auth=false root_path
    # '/.' harus menampilkan baris folder root, bukan tabel kosong.
    import shutil as _sh, subprocess as _sp, time as _time
    import urllib.request as _url
    _php = _sh.which('php')
    if _php:
        _www = pathlib.Path(_td) / 'www'
        (_www / 'tinyfilemanager/config.php').write_text(
            "<?php $use_auth=false; $root_path='/.'; "
            "$root_url='tinyfilemanager/rootfs'; ?>\n")
        _srv = _sp.Popen([_php, '-d', 'memory_limit=16M', '-S',
                          '127.0.0.1:18099', '-t', str(_www)],
                         stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
        try:
            _html = ''
            for _ in range(30):
                try:
                    _html = _url.urlopen(
                        'http://127.0.0.1:18099/tinyfilemanager/?p=',
                        timeout=2).read().decode(errors='replace')
                    break
                except Exception:
                    _time.sleep(0.2)
            check('tinyfm render daftar root tampil',
                  'fa-folder-o' in _html and 'Folder is empty' not in _html
                  and '</tfoot>' in _html)
        finally:
            _srv.terminate()

# Paritas package dengan builder STB HG680P: package aplikasi/utilitas
# bersama wajib ada di semua profil dan cabang; yang boleh berbeda hanya
# package sistem/perangkat. https-dns-proxy dan filter lama tidak masuk.
PARITAS = "luci luci-theme-material ttyd luci-app-ttyd luci-app-attendedsysupgrade php8 php8-cgi php8-fastcgi php8-fpm php8-mod-session php8-mod-ctype php8-mod-fileinfo php8-mod-zip php8-mod-iconv php8-mod-mbstring rtl8188fu-firmware wpad-mbedtls iw wifi-scripts wireless-regdb dnsmasq-full nftables iptables-nft ip6tables-nft iptables-mod-filter ip-full ca-bundle curl wget-ssl jsonfilter flock bash yq kmod-dummy kmod-inet-diag kmod-nft-socket kmod-nft-tproxy kmod-tun coreutils coreutils-base64 coreutils-mkfifo coreutils-nohup coreutils-sha256sum coreutils-stat coreutils-timeout conntrack blkid block-mount dosfstools e2fsprogs fdisk htop inotifywait kmod-fs-exfat kmod-fs-ext4 kmod-fs-ntfs3 kmod-usb-net-ipheth kmod-usb-storage kmod-usb-storage-uas libimobiledevice libimobiledevice-utils losetup lsblk mkf2fs nano parted picocom ppp ppp-mod-pppoe resize2fs tar usb-modeswitch usbmuxd usbutils uuidgen zoneinfo-asia".split()
for _args in [['official-25.12.7', '1024', 'wwand'],
              ['official-24.10.8', '1024', 'modemmanager'],
              ['official-25.12.7', '2048', 'wwand', 'profil=starlink'],
              ['official-24.10.8', '2048', 'modemmanager', 'profil=starlink'],
              ['immortal-25.12.2', '1024', 'wwand'],
              ['immortal-24.10.7', '1024', 'modemmanager']]:
    r = run(build + ['--dry-run'] + _args)
    _tok = next((l for l in r.stdout.splitlines()
                 if l.startswith('PACKAGES')), '').split()[2:]
    check('paritas STB lengkap ' + ' '.join(_args),
          r.returncode == 0 and set(PARITAS) <= set(_tok)
          and 'https-dns-proxy' not in _tok
          and len(_tok) == len(set(_tok)))

# Boot pertama tidak boleh menggantung: install package di uci-defaults
# (S10boot, sebelum network/LuCI) wajib timeout + stdin tertutup, dan
# reload rpcd/uhttpd hanya bila service-nya sudah hidup.
_inj = (root / 'scripts/inject-packages.py').read_text()
check('installer S99 latar belakang, bukan uci-defaults S10',
      'START=99' in _pkg.INIT and '&' in _pkg.INIT
      and 'flock -w' in _pkg.INIT and '-o' in _pkg.INIT
      and 'flock 9' not in _pkg.INIT and '.installed' in _pkg.INIT
      and 'dzawrt-firstboot-packages' in
      (root / 'scripts/inject-packages.py').read_text()
      and 'etc/uci-defaults/99-zz-dzawrt-packages' not in
      (root / 'scripts/inject-packages.py').read_text())
check('install boot pertama timeout+stdin tertutup',
      'timeout 300 apk add' in _inj and 'timeout 300 opkg install' in _inj
      and _inj.count('</dev/null') >= 4
      and 'pidof rpcd' in _inj and 'pidof uhttpd' in _inj)
check('ttyd enable saja di uci-defaults',
      'ttyd start' not in (root / 'files/etc/uci-defaults/99-dzawrt-r5s').read_text())

# Simulasi patch lebih baru: dropdown official-25.12.7, listing resmi
# sudah 25.12.8 -> dry-run memakai official 25.12.8 persis.
import tempfile as _tf
with _tf.TemporaryDirectory() as _td:
    _listing = pathlib.Path(_td) / 'listing.html'
    _listing.write_text('<a href="25.12.7/">x</a><a href="25.12.8/">x</a>')
    _r = run(build + ['official-25.12.7', '1024', 'wwand'],
             env={'DZAWRT_VERSION_LISTING_FILE': str(_listing),
                  'DZAWRT_SKIP_VERIFY': '1'})
    check('simulasi patch 25.12.8 terdeteksi dari dropdown 25.12.7',
          _r.returncode == 0 and 'sumber: official 25.12.8' in _r.stdout)
    _notes = run(['bash', str(root / 'scripts/make-notes.sh'), 'official',
                  '25.12.8', '25.12.8', '1024', 'wwand',
                  'profil=umum,nikki=off,openclash=off,tomato=off,adguard=off,jarviswrt=off,panel_dzawrt=on,optimasi_starlink=off,modemdata=selalu-25'])
    check('notes simulasi menyebut 25.12.8 persis',
          '# NanoPi R5S umum — OpenWrt Official 25.12.8' in _notes.stdout
          and 'releases/tag' not in _notes.stdout
          and 'https://' not in _notes.stdout)


# Pilihan ringan: TinyFM+PHP dan alat tambahan mengikuti centang persis.
_r = run(build + ['official-25.12.7', '1024', 'wwand',
                  'tinyfilemanager=false', 'alat_tambahan=false'])
_pkgs = _r.stdout.split('PACKAGES ImageBuilder:')[1].splitlines()[0].split()
check('tinyfm+alat mati tidak masuk rootfs',
      _r.returncode == 0 and not any(x.startswith('php8') for x in _pkgs)
      and not ({'htop','nano','parted','e2fsprogs','fdisk','lsblk',
                'resize2fs','dosfstools'} & set(_pkgs))
      and 'tinyfilemanager=off,alat_tambahan=off' in _r.stdout)
_r = run(build + ['official-25.12.7', '1024', 'wwand'])
_pkgs = _r.stdout.split('PACKAGES ImageBuilder:')[1].splitlines()[0].split()
check('tinyfm+alat bawaan tetap masuk',
      'php8-fpm' in _pkgs and 'htop' in _pkgs and 'parted' in _pkgs)
_r = run(build + ['official-25.12.7', '1024', 'wwand',
                  'tinyfilemanager=true', 'alat_tambahan=false'])
_pkgs = _r.stdout.split('PACKAGES ImageBuilder:')[1].splitlines()[0].split()
check('tinyfm on alat off terpisah',
      'php8-fpm' in _pkgs and 'htop' not in _pkgs)
check('cache ImageBuilder terverifikasi SHA',
      'DZAWRT_IB_CACHE' in (root / 'scripts/build-r5s.sh').read_text()
      and 'actions/cache@v4' in wf)
check('gerbang verifikasi boot + cek update aplikasi ada',
      'verify-boot-r5s.py' in (root / 'scripts/build-r5s.sh').read_text()
      and (root / 'scripts/update-apps.py').exists()
      and 'update-apps.py' in (root / '.github/workflows/builder-nanopi-r5s.yml').read_text())
check('workflow tes tiap push ada',
      (root / 'workflow-siap/tests.yml').exists()
      and 'push:' in (root / 'workflow-siap/tests.yml').read_text())

_signing_key = root / 'files/etc/apk/keys/dzawrt-signing.pub'
check('kunci publik tanda tangan paket DzaWrt di overlay',
      _signing_key.exists()
      and 'BEGIN PUBLIC KEY' in _signing_key.read_text()
      and 'END PUBLIC KEY' in _signing_key.read_text())

print(f'{sum(ok)}/{len(ok)} lulus')
sys.exit(0 if all(ok) else 1)
