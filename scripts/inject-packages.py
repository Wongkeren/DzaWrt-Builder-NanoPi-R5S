#!/usr/bin/env python3
"""Tanam package DzaWrt terpilih ke overlay NanoPi R5S (.ipk 24, .apk 25).
Pemakaian: inject-packages.py [--dry-run] <pkgver> <overlay> [daftar|-]
Release belum ada: peringatan, build lanjut (DZAWRT_PACKAGES=wajib menggagalkan, =off mati).
"""
import hashlib, json, os, pathlib, re, sys
import urllib.error, urllib.request

UA = {'User-Agent': 'DzaWrt-Builder/1.0', 'Accept': 'application/vnd.github+json'}
REPO = os.environ.get('DZAWRT_PACKAGE_REPO', 'Wongkeren/DzaWrt-Builder-Package-OpenWrt')
API = os.environ.get('DZAWRT_PACKAGE_API', 'https://api.github.com')
CHOICES = {
    'panel_dzawrt': ('dzawrt',),
    'jarviswrt': ('jarviswrt',),
    'optimasi_starlink': ('optimasi-starlink', 'luci-app-optimasi-starlink'),
}
DEFAULTS = {'panel_dzawrt': 'true', 'jarviswrt': 'false', 'optimasi_starlink': 'false'}
INSTALL = '''#!/bin/sh
# Pasang satu-satu offline; rpcd/uhttpd dimulai ulang agar objek ubus terdaftar (tanpa itu RPCError).
# Gagal -> exit 1 agar uci-defaults dicoba lagi boot berikutnya.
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
for f in /root/dzawrt-packages/dzawrt-*; do
  [ -f "$f" ] || continue
  [ -x /usr/bin/dzawrt ] || { echo "VERIFIKASI GAGAL: panel dzawrt"; rc=1; }
done
for f in /root/dzawrt-packages/jarviswrt-*; do
  [ -f "$f" ] || continue
  command -v jarviswrt >/dev/null 2>&1 || {
    echo "VERIFIKASI GAGAL: jarviswrt"; rc=1; }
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


def list_releases():
    releases = []
    for page in range(1, 11):
        batch = json.loads(fetch(
            f'{API}/repos/{REPO}/releases?per_page=100&page={page}'))
        if not batch:
            break
        releases.extend(batch)
        if len(batch) < 100:
            break
    return releases


def release_candidates(releases, version):
    """Release package versi ini (tag unik baru + latest lama), terbaru dulu."""
    prefix = f'package-{version}-'
    legacy = f'latest-package-{version}'
    picked = [r for r in releases
              if not r.get('draft')
              and (r.get('tag_name', '').startswith(prefix)
                   or r.get('tag_name') == legacy)]
    return sorted(picked,
                  key=lambda r: (r.get('published_at') or
                                 r.get('created_at') or '',
                                 r.get('tag_name', '')),
                  reverse=True)


def newest_asset(releases, version, pkg, ext):
    """Asset package dari Release terbaru yang memuatnya."""
    for release in release_candidates(releases, version):
        best = None
        for asset in release.get('assets', []):
            name = asset.get('name', '')
            if name.endswith('.' + ext) and \
                    re.match(rf'{re.escape(pkg)}[-_]', name):
                if best is None or name > best['name']:
                    best = asset
        if best is not None:
            return release, best
    return None, None


def release_sums(release):
    sums = {}
    for asset in release.get('assets', []):
        if asset.get('name') == 'SHA256SUMS.txt':
            for line in fetch(asset['browser_download_url']).decode().splitlines():
                parts = line.split()
                if len(parts) == 2:
                    sums[parts[1].lstrip('*')] = parts[0]
    return sums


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
              f'package-{version}-<tanggal>-run<id> terbaru repo {REPO}, verifikasi SHA256, '
              f'tanam ke /root/dzawrt-packages + pemasang boot pertama.')
        print('Dry-run: tanpa jaringan, tidak ada berkas ditulis.')
        return 0
    ext = 'apk' if version.startswith('25.') else 'ipk'
    try:
        releases = list_releases()
        if not release_candidates(releases, version):
            raise RuntimeError(
                f'belum ada Release package-{version}-<tanggal>-run<id> '
                f'atau latest-package-{version} — jalankan Builder '
                'Package dulu sampai hijau, baru builder ini')
        dest = overlay / 'root/dzawrt-packages'
        dest.mkdir(parents=True, exist_ok=True)
        n = 0
        for pkg in pkgs:
            release, a = newest_asset(releases, version, pkg, ext)
            if a is None:
                print(f'PERINGATAN: package {pkg} tidak ada di Release '
                      f'package {version} mana pun')
                continue
            data = fetch(a['browser_download_url'])
            digest = hashlib.sha256(data).hexdigest()
            expected = release_sums(release).get(a['name'])
            if not expected:
                raise RuntimeError(
                    f'SHA256SUMS.txt Release {release["tag_name"]} '
                    f'tidak memuat {a["name"]}')
            if digest != expected:
                raise RuntimeError(f'SHA256 {a["name"]} tidak cocok')
            (dest / a['name']).write_bytes(data)
            n += 1
            print(f'Package tertanam: {a["name"]} '
                  f'dari Release {release["tag_name"]} sha256={digest}')
        if not n:
            raise RuntimeError(f'tidak ada package .{ext} terpilih terunduh')
        script = overlay / 'etc/uci-defaults/99-zz-dzawrt-packages'
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(INSTALL)
        script.chmod(0o755)
        print(f'{n} package DzaWrt tertanam di overlay')
        return 0
    except urllib.error.HTTPError as e:
        # 404 = release belum terbit, bukan package rusak.
        sebab = (f'Release package {version} belum terbit '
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
