#!/usr/bin/env python3
"""Tanam package DzaWrt terpilih ke overlay NanoPi R5S (.ipk 24, .apk 25).
Pemakaian: inject-packages.py [--dry-run] <pkgver> <overlay> [daftar|-]
Package terpilih wajib tertanam: gagal unduh = build gagal jelas (DZAWRT_PACKAGES=longgar peringatan saja, =off mati).
"""
import hashlib, json, os, pathlib, re, sys, time
import urllib.parse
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
# Pasang satu-satu offline urutan dependensi; rpcd di-reload agar objek ubus terdaftar.
# Gagal -> exit bukan 0, penanda .installed tidak ditulis, dicoba lagi
# boot berikutnya.
LOG=/root/dzawrt-packages/install.log
mkdir -p /root/dzawrt-packages
rc=0
{
echo "== Pasang package DzaWrt $(date) =="
found=0
# Urutan dependensi dulu: mesin optimasi-starlink sebelum LuCI-nya,
# agar pasang offline satu-satu tidak gagal dependensi di boot pertama.
files=""
for pat in 'dzawrt-*' 'jarviswrt-*' 'optimasi-starlink-*' \
           'luci-app-optimasi-starlink-*' '*.apk' '*.ipk'; do
  for f in /root/dzawrt-packages/$pat; do
    [ -f "$f" ] || continue
    case " $files " in *" $f "*) ;; *) files="$files $f" ;; esac
  done
done
for f in $files; do
  found=1
  case "$f" in
    # Timeout + stdin tertutup wajib: install/postinst yang menggantung
    # tanpa batas tidak boleh menahan installer boot pertama selamanya.
    *.apk) timeout 300 apk add --allow-untrusted --force-non-repository "$f" </dev/null ;;
    *.ipk) timeout 300 opkg install "$f" </dev/null ;;
  esac
  st=$?
  echo "pasang $f rc=$st"
  [ "$st" = 0 ] || rc=1
done
[ "$found" = 1 ] || { echo "tidak ada package tertanam"; rc=1; }
[ -f /usr/libexec/rpcd/optimasi-starlink ] && \
  chmod 755 /usr/libexec/rpcd/optimasi-starlink
for f in /root/dzawrt-packages/luci-app-optimasi-starlink*; do
  [ -f "$f" ] || continue
  [ -x /usr/libexec/rpcd/optimasi-starlink ] && [ -x /usr/bin/optimasi-starlink ] || {
    echo "VERIFIKASI GAGAL: backend optimasi-starlink tidak terpasang"; rc=1; }
done
for f in /root/dzawrt-packages/dzawrt-*; do
  [ -f "$f" ] || continue
  [ -x /usr/bin/dzawrt ] || { echo "VERIFIKASI GAGAL: panel dzawrt"; rc=1; }
done
for f in /root/dzawrt-packages/jarviswrt-*; do
  [ -f "$f" ] || continue
  command -v jarviswrt >/dev/null 2>&1 || {
    echo "VERIFIKASI GAGAL: jarviswrt"; rc=1; }
done
# Backend rpcd wajib executable; mode 644 membuat rpcd melewati
# plugin dan LuCI RPCError Object not found.
[ -f /usr/libexec/rpcd/optimasi-starlink ] && \
  chmod 755 /usr/libexec/rpcd/optimasi-starlink
rm -f /tmp/luci-indexcache.*
rm -rf /tmp/luci-modulecache
# rpcd cukup reload/SIGHUP, JANGAN restart (mematikan ubus/sesi).
# Verifikasi objek ubus hanya bila rpcd sudah hidup.
pidof rpcd >/dev/null 2>&1 && timeout 10 /etc/init.d/rpcd reload </dev/null 2>/dev/null
for f in /root/dzawrt-packages/luci-app-optimasi-starlink*; do
  [ -f "$f" ] || continue
  if pidof rpcd >/dev/null 2>&1 && \
     ! timeout 5 ubus list optimasi-starlink </dev/null >/dev/null 2>&1; then
    for p in $(pidof rpcd 2>/dev/null); do kill -HUP "$p" 2>/dev/null; done
    sleep 1
    timeout 5 ubus list optimasi-starlink </dev/null >/dev/null 2>&1 || {
      echo "VERIFIKASI GAGAL: objek ubus optimasi-starlink"; rc=1; }
  fi
done
pidof uhttpd >/dev/null 2>&1 && timeout 10 /etc/init.d/uhttpd reload </dev/null 2>/dev/null
echo "== Selesai rc=$rc =="
} >> "$LOG" 2>&1
exit $rc
'''

# Installer TIDAK jalan di uci-defaults/S10boot: tahap itu sebelum
# network (S20) dan LuCI (S50), satu postinst menggantung membuat
# LAN/LuCI tidak pernah naik (terbukti NanoPi run #16/#17). Installer
# jalan sebagai init S99 di latar belakang sesudah network/LuCI,
# boot selesai tanpa menunggu; gagal dicoba lagi boot berikutnya.
INIT = """#!/bin/sh /etc/rc.common
START=99
STOP=10
start() {
  marker="${DZAWRT_FIRSTBOOT_MARKER:-/root/dzawrt-packages/.installed}"
  installer="${DZAWRT_FIRSTBOOT_INSTALLER:-/usr/libexec/dzawrt-firstboot-packages}"
  log="${DZAWRT_FIRSTBOOT_LOG:-/root/dzawrt-packages/install.log}"
  [ -f "$marker" ] && return 0
  (
    mkdir -p "$(dirname "$marker")" 2>/dev/null
    # flock berbatas waktu: tiga installer berbagi satu lock dan tiap
    # installer dibatasi timeout keras 900 detik, jadi antre terlama
    # yang wajar dua installer penuh. flock -o menutup fd lock sebelum
    # installer jalan, sehingga anak installer yang menggantung tidak
    # mewarisi fd dan tidak mengunci installer boot berikutnya.
    # Gagal lock/installer: penanda tidak ditulis, log jujur, dan
    # installer dicoba lagi boot berikutnya tanpa menahan boot ini.
    # Gagal (mis. belum ada internet) dicoba lagi tiap 60 detik
    # sampai 30 kali di boot yang sama, tanpa menunggu boot
    # berikutnya; lock dilepas di antara percobaan.
    percobaan=1
    while :; do
    flock -w "${DZAWRT_FIRSTBOOT_LOCK_WAIT:-1920}" -E 75 -o \\
      "${DZAWRT_FIRSTBOOT_LOCK:-/tmp/dzawrt-firstboot.lock}" \\
      sh -c '
        exec 3>&- 4>&- 5>&- 6>&- 7>&- 8>&- 9>&-
        [ -f "$1" ] && exit 0
        timeout "${DZAWRT_FIRSTBOOT_TIMEOUT:-900}" "$2" </dev/null
        rc=$?
        [ "$rc" = 0 ] && touch "$1"
        exit "$rc"
      ' sh "$marker" "$installer" </dev/null
    rc=$?
      [ "$rc" = 0 ] && break
      [ "$percobaan" -ge "${DZAWRT_FIRSTBOOT_RETRY_MAX:-30}" ] && break
      percobaan=$((percobaan+1))
      sleep "${DZAWRT_FIRSTBOOT_RETRY_WAIT:-60}"
    done
    if [ "$rc" != 0 ]; then
      echo "== Installer package DzaWrt gagal rc=$rc $(date); penanda .installed tidak ditulis, dicoba lagi boot berikutnya ==" >> "$log" 2>/dev/null
    fi
    exit "$rc"
  ) </dev/null >/dev/null 2>&1 &
  return 0
}
"""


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


TOKEN = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN') or ''
WEB = os.environ.get('DZAWRT_PACKAGE_WEB', 'https://github.com')
SLEEP = time.sleep


def fetch(url):
    """Unduh dengan retry/backoff; token workflow hanya ke API GitHub.

    Rate limit API tanpa token (403) tidak boleh menghilangkan package:
    jalur utama halaman Release web, API hanya cadangan bertoken.
    """
    headers = {'User-Agent': UA['User-Agent']}
    if url.startswith(API):
        headers['Accept'] = UA['Accept']
        if TOKEN:
            headers['Authorization'] = f'Bearer {TOKEN}'
    retries = int(os.environ.get('DZAWRT_FETCH_RETRIES', '4'))
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (403, 429, 500, 502, 503, 504) \
                    or attempt >= retries:
                raise
            ra = e.headers.get('Retry-After')
            wait = min(60, int(ra)) if ra is not None else \
                (2, 5, 10, 20)[min(attempt, 3)]
            print(f'Unduh {url} HTTP {e.code}, coba lagi '
                  f'{attempt + 1}/{retries} sesudah {wait} detik')
            SLEEP(wait)
        except urllib.error.URLError:
            if attempt >= retries:
                raise
            SLEEP((2, 5, 10, 20)[min(attempt, 3)])


def releases_via_web(version):
    """Daftar Release package dari halaman web + expanded_assets.

    Tanpa GitHub API, jadi tidak kena rate limit API. Tag unik
    package-<versi>-<tanggal>-run<id> diurutkan terbaru dulu,
    tag latest lama terakhir.
    """
    html = fetch(f'{WEB}/{REPO}/releases').decode('utf-8', 'replace')
    tags = sorted(set(re.findall(
        rf'package-{re.escape(version)}-[0-9]{{8}}-[0-9]{{6}}-run[0-9]+-[0-9]+',
        html)), reverse=True)
    if f'latest-package-{version}' in html:
        tags.append(f'latest-package-{version}')
    releases = []
    for tag in tags:
        page = fetch(f'{WEB}/{REPO}/releases/expanded_assets/{tag}') \
            .decode('utf-8', 'replace')
        assets = []
        for href in re.findall(r'href="([^"]*/releases/download/[^"]+)"',
                               page):
            name = urllib.parse.unquote(href.rsplit('/', 1)[-1])
            url = href if href.startswith('http') else WEB + href
            if all(a['name'] != name for a in assets):
                assets.append({'name': name,
                               'browser_download_url': url})
        if assets:
            releases.append({'tag_name': tag, 'assets': assets,
                             'draft': False, 'published_at': ''})
    return releases


def list_releases(version=None):
    """Release package: halaman web dulu, API bertoken cadangan."""
    if version:
        try:
            releases = releases_via_web(version)
            if release_candidates(releases, version):
                return releases
            print('Halaman Release web kosong untuk versi ini, '
                  'coba GitHub API')
        except Exception as e:
            print(f'Halaman Release web gagal ({e}), coba GitHub API')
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
                  key=lambda r: (r.get('tag_name', '').startswith(prefix),
                                 r.get('published_at') or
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
    mode = os.environ.get('DZAWRT_PACKAGES', 'wajib').lower()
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
        releases = list_releases(version)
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
                raise RuntimeError(
                    f'package {pkg} tidak ada di Release package '
                    f'{version} mana pun')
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
        script = overlay / 'usr/libexec/dzawrt-firstboot-packages'
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(INSTALL)
        script.chmod(0o755)
        init = overlay / 'etc/init.d/dzawrt-firstboot-packages'
        init.parent.mkdir(parents=True, exist_ok=True)
        init.write_text(INIT)
        init.chmod(0o755)
        rcd = overlay / 'etc/rc.d'
        rcd.mkdir(parents=True, exist_ok=True)
        link = rcd / 'S99dzawrt-firstboot-packages'
        link.unlink(missing_ok=True)
        link.symlink_to('../init.d/dzawrt-firstboot-packages')
        print(f'{n} package DzaWrt tertanam di overlay')
        return 0
    except urllib.error.HTTPError as e:
        # 404 = release belum terbit, bukan package rusak.
        sebab = (f'Release package {version} belum terbit '
                 f'(HTTP 404) — jalankan Builder Package dulu sampai '
                 f'hijau, baru builder ini' if e.code == 404 else str(e))
        print(f'PERINGATAN: package DzaWrt tidak tertanam ({version}): {sebab}')
        if mode != 'longgar':
            return 1
        print('Build lanjut tanpa package tertanam.')
        return 0
    except Exception as e:
        print(f'PERINGATAN: package DzaWrt tidak tertanam ({version}): {e}')
        if mode != 'longgar':
            return 1
        print('Build lanjut tanpa package tertanam.')
        return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
