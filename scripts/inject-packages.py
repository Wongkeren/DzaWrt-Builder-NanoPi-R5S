#!/usr/bin/env python3
"""Tanam package DzaWrt terpilih ke overlay ImageBuilder NanoPi R5S.

Pilihan sama builder STB: panel_dzawrt (package dzawrt), jarviswrt,
optimasi_starlink (optimasi-starlink + luci-app-optimasi-starlink),
control_manager (control-manager + luci-app-control-manager).
Mengambil release Builder
Package per versi format yang cocok (.ipk 24, .apk 25), verifikasi
SHA256, taruh di overlay /root/dzawrt-packages/ + skrip first-boot
pemasangnya. Semua pilihan mati: tidak unduh apa pun.
Bila release belum ada: peringatan jelas, build lanjut tanpa package.
DZAWRT_PACKAGES=wajib menggagalkan, =off mematikan.

Pemakaian:
  inject-packages.py [--dry-run] <pkgver> <overlay> [panel_dzawrt,jarviswrt,optimasi_starlink,control_manager]
Pilihan juga bisa dari env JARVISWRT/PANEL_DZAWRT/OPTIMASI_STARLINK/CONTROL_MANAGER
(true/false/on/off/1/0; panel_dzawrt bawaan true). Argumen daftar
mengalahkan env; daftar kosong eksplisit ditulis '-'.
--dry-run: cetak rencana saja, tanpa jaringan, tanpa menulis berkas.
"""
import hashlib, json, os, pathlib, re, sys
import urllib.error, urllib.request

UA = {'User-Agent': 'DzaWrt-Builder/1.0', 'Accept': 'application/vnd.github+json'}
REPO = os.environ.get('DZAWRT_PACKAGE_REPO', 'Wongkeren/DzaWrt-Builder-Package-OpenWrt')
API = os.environ.get('DZAWRT_PACKAGE_API', 'https://api.github.com')
# Pilihan workflow -> package di release Builder Package.
CHOICES = {
    'panel_dzawrt': ('dzawrt',),
    'jarviswrt': ('jarviswrt',),
    'optimasi_starlink': ('optimasi-starlink', 'luci-app-optimasi-starlink'),
    'control_manager': ('control-manager', 'luci-app-control-manager'),
}
DEFAULTS = {'panel_dzawrt': 'true', 'jarviswrt': 'false', 'optimasi_starlink': 'false',
            'control_manager': 'false'}
INSTALL = '''#!/bin/sh
# Pasang package DzaWrt tertanam (offline, dependensi sudah di rootfs).
# Satu-satu per berkas: satu package gagal tidak menggagalkan yang lain.
# Sesudah pasang: cache LuCI dibersihkan dan rpcd/uhttpd di-restart agar
# objek ubus package LuCI terdaftar; tanpa itu LuCI tampil
# RPCError "Object not found" (terbukti Flippy 2026-12-21: postinst
# rpcd restart berjalan saat rpcd belum hidup di boot pertama).
# Gagal pasang/verifikasi -> exit 1, berkas uci-defaults ini TIDAK
# dihapus sistem dan dicoba lagi boot berikutnya (dulu selalu exit 0,
# kegagalan hilang diam-diam dan tidak pernah dicoba ulang).
LOG=/root/dzawrt-packages/install.log
mkdir -p /root/dzawrt-packages
rc=0
{
echo "== Pasang package DzaWrt $(date) =="
found=0
for f in /root/dzawrt-packages/*.apk /root/dzawrt-packages/*.ipk; do
  [ -f "$f" ] || continue
  found=1
  case "$f" in
    *.apk) apk add --allow-untrusted "$f" ;;
    *.ipk) opkg install "$f" ;;
  esac
  st=$?
  echo "pasang $f rc=$st"
  [ "$st" = 0 ] || rc=1
done
[ "$found" = 1 ] || { echo "tidak ada package tertanam"; rc=1; }
# Verifikasi hasil pasang sesuai berkas yang tertanam.
for f in /root/dzawrt-packages/dzawrt-*; do
  [ -f "$f" ] || continue
  [ -x /usr/bin/dzawrt ] || { echo "VERIFIKASI GAGAL: panel dzawrt"; rc=1; }
done
for f in /root/dzawrt-packages/jarviswrt-*; do
  [ -f "$f" ] || continue
  command -v jarviswrt >/dev/null 2>&1 || {
    echo "VERIFIKASI GAGAL: jarviswrt"; rc=1; }
done
for f in /root/dzawrt-packages/control-manager-*; do
  [ -f "$f" ] || continue
  [ -x /usr/bin/controlmanager ] || {
    echo "VERIFIKASI GAGAL: control-manager"; rc=1; }
done
rm -f /tmp/luci-indexcache.*
rm -rf /tmp/luci-modulecache
/etc/init.d/rpcd restart 2>/dev/null || /etc/init.d/rpcd reload 2>/dev/null
/etc/init.d/uhttpd reload 2>/dev/null
echo "== Selesai rc=$rc =="
} >> "$LOG" 2>&1
exit $rc
'''


def truthy(value):
    return str(value).strip().lower() in ('true', 'on', '1', 'yes', 'ya')


def selected(args):
    """Pilihan terpilih dari argumen daftar koma, atau env."""
    if len(args) > 2:
        if args[2] in ('', '-'):
            return []
        picked = [p.strip() for p in args[2].split(',') if p.strip()]
        bad = [p for p in picked if p not in CHOICES]
        if bad:
            raise SystemExit(f'Pilihan package tidak dikenal: {",".join(bad)} '
                             f'(pilih dari {",".join(CHOICES)})')
        return [c for c in CHOICES if c in picked]
    return [c for c in CHOICES
            if truthy(os.environ.get(c.upper(), DEFAULTS[c]))]


def wanted(picked):
    return tuple(pkg for c in picked for pkg in CHOICES[c])


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def main(argv):
    args = [a for a in argv[1:] if a != '--dry-run']
    dry = '--dry-run' in argv[1:]
    if len(args) < 2:
        print(__doc__)
        return 2
    version, overlay = args[0], pathlib.Path(args[1])
    picked = selected(args)
    pkgs = wanted(picked)
    mode = os.environ.get('DZAWRT_PACKAGES', 'auto').lower()
    print(f'Package DzaWrt terpilih: {",".join(picked) if picked else "(tidak ada)"}'
          f' -> {",".join(pkgs) if pkgs else "-"}, format {version}')
    if mode == 'off':
        print('Penanaman package dimatikan (DZAWRT_PACKAGES=off), tidak unduh.')
        return 0
    if not pkgs:
        print('Semua pilihan package mati: tidak unduh apa pun.')
        return 0
    if dry:
        print(f'Rencana: ambil {",".join(pkgs)} dari release '
              f'latest-package-{version} repo {REPO}, verifikasi SHA256, '
              f'tanam ke /root/dzawrt-packages + pemasang first-boot.')
        print('Dry-run: tanpa jaringan, tidak ada berkas ditulis.')
        return 0
    ext = 'apk' if version.startswith('25.') else 'ipk'
    try:
        tag = f'latest-package-{version}'
        release = json.loads(fetch(f'{API}/repos/{REPO}/releases/tags/{tag}'))
        sums, found = {}, {}
        for a in release.get('assets', []):
            if a.get('name') == 'SHA256SUMS.txt':
                for line in fetch(a['browser_download_url']).decode().splitlines():
                    p = line.split()
                    if len(p) == 2:
                        sums[p[1].lstrip('*')] = p[0]
            if a.get('name', '').endswith('.' + ext):
                for pkg in pkgs:
                    if re.match(rf'{re.escape(pkg)}[-_]', a['name']):
                        if pkg not in found or a['name'] > found[pkg]['name']:
                            found[pkg] = a
        if not found:
            raise RuntimeError(f'release {tag} tanpa package .{ext} terpilih')
        dest = overlay / 'root/dzawrt-packages'
        dest.mkdir(parents=True, exist_ok=True)
        n = 0
        for pkg in pkgs:
            a = found.get(pkg)
            if not a:
                print(f'PERINGATAN: package {pkg} tidak ada di {tag}')
                continue
            data = fetch(a['browser_download_url'])
            digest = hashlib.sha256(data).hexdigest()
            if sums.get(a['name']) and digest != sums[a['name']]:
                raise RuntimeError(f'SHA256 {a["name"]} tidak cocok')
            (dest / a['name']).write_bytes(data)
            n += 1
            print(f'Package tertanam: {a["name"]} sha256={digest}')
        script = overlay / 'etc/uci-defaults/99-zz-dzawrt-packages'
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(INSTALL)
        script.chmod(0o755)
        print(f'{n} package DzaWrt tertanam di overlay')
        return 0
    except urllib.error.HTTPError as e:
        # 404 = release latest-package-<versi> belum terbit (Builder
        # Package belum hijau untuk versi ini), bukan package rusak.
        sebab = (f'release latest-package-{version} belum terbit '
                 f'(HTTP 404) — jalankan Builder Package dulu sampai '
                 f'hijau, baru builder ini' if e.code == 404 else str(e))
        print(f'PERINGATAN: package DzaWrt tidak tertanam ({version}): {sebab}')
        if mode == 'wajib':
            return 1
        print('Build lanjut tanpa package tertanam.')
        return 0
    except Exception as e:
        print(f'PERINGATAN: package DzaWrt tidak tertanam ({version}): {e}')
        if mode == 'wajib':
            return 1
        print('Build lanjut tanpa package tertanam.')
        return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
