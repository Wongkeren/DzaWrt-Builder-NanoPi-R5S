#!/usr/bin/env python3
"""Tanam aplikasi pilihan ke overlay ImageBuilder NanoPi R5S.

Pilihan sama builder STB: nikki, openclash, tomato, adguard
(dzaparental/jarviswrt/panel_dzawrt di inject-packages.py).
modemdata SELALU tertanam dari files/root/dzawrt-apps-vendor/.
Unduhan upstream terpaku SHA256; hasil di overlay /root/dzawrt-apps/
+ uci-defaults pemasang offline saat boot pertama. AdGuard tidak
diunduh di sini: package ImageBuilder adguardhome +
luci-app-adguardhome, di sini hanya uci-defaults topologi amannya.
Nikki/OpenClash/Tomato tersedia 23/24/25 (.ipk upstream terpaku
SHA256 cabang 23/24, .apk cabang 25; Nikki 23.05 v1.25.0, 24.10
v1.27.0). modemdata hanya .apk cabang 25, dilewati di 23/24.

Pemakaian:
  inject-apps.py [--dry-run] <pkgver> <overlay> [nikki,openclash,...]
Pilihan juga bisa dari env NIKKI/OPENCLASH/TOMATO/ADGUARD
(true/false/on/off/1/0). Argumen daftar mengalahkan env.
--dry-run: cetak rencana saja, tanpa jaringan, tanpa menulis berkas.
"""
import base64, hashlib, io, os, pathlib, shutil, sys, tarfile
import urllib.request

UA = {'User-Agent': 'DzaWrt-Builder/1.0'}
APPS = ('nikki', 'openclash', 'tomato', 'adguard')
NIKKI_FEED = 'https://nikkinikki.pages.dev/openwrt-25.12/aarch64_generic/nikki/'
# (nama berkas, URL, sha256 terpaku)
NIKKI = [
    ('luci-app-nikki-1.27.0-r1.apk', NIKKI_FEED + 'luci-app-nikki-1.27.0-r1.apk',
     'bc4290bdb532b5020f81e6d16f1ebd07d2e55b81ee00d24829d156a0b8cf7379'),
    ('nikki-2026.12.12-r1.apk', NIKKI_FEED + 'nikki-2026.12.12-r1.apk',
     '28ad9a36f94cb3d7add037f0ed756538fdd0e7a22c5fb04d40d4619e1f5d82fa'),
    ('mihomo-meta-1.19.35.apk', NIKKI_FEED + 'mihomo-meta-1.19.35.apk',
     'c51d930b02c6a197238d7aa92e58cadd035160c7915f9b6b4858bc838f3a23b9'),
]
OPENCLASH = [
    ('luci-app-openclash-0.48.002.apk',
     'https://github.com/vernesong/OpenClash/releases/download/v0.48.002/luci-app-openclash-0.48.002.apk',
     'f7ebbd43f9be15c5e6df26e5d0c03d50d0bb8f7fa4cc0d2c2bf048b08c0b155b'),
    # Core mihomo: diekstrak first-boot ke /etc/openclash/core/clash_meta.
    ('mihomo-linux-arm64-v1.19.35.gz',
     'https://github.com/MetaCubeX/mihomo/releases/download/v1.19.35/mihomo-linux-arm64-v1.19.35.gz',
     'c905e5b269be631c0b0335ea23e26693d168f01ffc6bedcd818f6e7fa86fcf94'),
]

# Nikki .ipk upstream: tar release resmi per cabang, SHA256 tar dan
# tiap .ipk di dalamnya terpaku. 24.10 = v1.27.0, 23.05 = v1.25.0
# (release Nikki terbaru tidak lagi menerbitkan asset 23.05).
NIKKI_TAR = {
    '24': ('nikki_aarch64_generic-openwrt-24.10.tar.gz',
           'https://github.com/nikkinikki-org/OpenWrt-nikki/releases/download/v1.27.0/nikki_aarch64_generic-openwrt-24.10.tar.gz',
           'ecc21db86a6dfbc80553c503739ba979c6f2df2e462564b850c1aabc4e14f905',
           [('luci-app-nikki_1.27.0-r1_all.ipk','09f85dfdcd4680b31bca426f789d4ef1f5e011a1d216b4d8a17c10cc03dd6bfd'),
            ('nikki_2026.12.12-r1_aarch64_generic.ipk','8698c56926bfb898c03b02048f8fe24a2396d01dd210cbada66546dd36a38959'),
            ('mihomo-meta_1.19.35_aarch64_generic.ipk','d525ffe3fedc9d818ed364f53ddeaea6f13b0b2faf4d8e2a07d16e99538649de')]),
    '23': ('nikki_aarch64_generic-openwrt-23.05.tar.gz',
           'https://github.com/nikkinikki-org/OpenWrt-nikki/releases/download/v1.25.0/nikki_aarch64_generic-openwrt-23.05.tar.gz',
           '6f39d8442e4c7f1bc71a96680c745a2efa45c8d42f7e9038fa5d04d9f55b20ac',
           [('luci-app-nikki_1.25.0_all.ipk','77f529570d528c79fffa082b0ce11787d10be4b795eb6b587d4d1038084651d4'),
            ('nikki_2025.12.21-1_aarch64_generic.ipk','8d7183f6e7a962dcd9fc2bc00798728a82bd842725524ae16ed6b2f74dee00c5')]),
}
OPENCLASH_IPK = ('luci-app-openclash_0.48.002_all.ipk',
    'https://github.com/vernesong/OpenClash/releases/download/v0.48.002/luci-app-openclash_0.48.002_all.ipk',
    'f3f0d0514553aea8d542c62dc52ac26d1f79dbda24204280f1cb8ea7fff71e9e')

TOMATO_BASE = 'https://github.com/dudul19/luci-app-tomato-tunnel/releases/download/v1.8.2/'
TOMATO = {
    'apk': [
        ('luci-app-tomato-tunnel_1.8.2_aarch64_generic.apk',
         TOMATO_BASE + 'luci-app-tomato-tunnel_1.8.2_aarch64_generic.apk',
         'd4e2329a9a9013226117e470cdca16fbf8869a0b8f7520926af945d94a6dbc2d'),
        ('tomato-tunnel-xray_26.11.9_aarch64_generic.apk',
         TOMATO_BASE + 'tomato-tunnel-xray_26.11.9_aarch64_generic.apk',
         'b885972253f910aa28a2c068cc33097c074a5d1edfacea9a48d1475780af7d19'),
    ],
    'ipk': [
        ('luci-app-tomato-tunnel_1.8.2_aarch64_generic.ipk',
         TOMATO_BASE + 'luci-app-tomato-tunnel_1.8.2_aarch64_generic.ipk',
         'ef16746e170c567c358f3531825b4100350138f5635b68ce903a70214f01e967'),
        ('tomato-tunnel-xray_26.11.9_aarch64_generic.ipk',
         TOMATO_BASE + 'tomato-tunnel-xray_26.11.9_aarch64_generic.ipk',
         'c246e6be55afa7e88265b9179c603e496255298820503eb0ba5a8ad8798f54c8'),
    ],
}
# modemdata selalu: salinan vendor di repo, terpaku SHA256.
MODEMDATA = [
    ('modemdata-20261017-r1.apk',
     'e1b0313ff57fe362b301fce26370c9149025b9837d52995e15eaa5bec7d0bc00'),
    ('luci-app-modemdata-1.0.32-r20260709.apk',
     '9842b779b2218d6a73dde70bbd4569d98fc3047ba139c951b8c374edc93d8132'),
]
VENDOR = pathlib.Path(__file__).resolve().parents[1] / 'files/root/dzawrt-apps-vendor'

INSTALL = '''#!/bin/sh
# Pasang aplikasi tertanam offline saat boot pertama (dependensi
# resmi sudah di image via ImageBuilder). Gagal tidak menggagalkan boot.
LOG=/root/dzawrt-apps/install.log
mkdir -p /root/dzawrt-apps
{
echo "== Pasang aplikasi DzaWrt $(date) =="
if ls /root/dzawrt-apps/*.apk >/dev/null 2>&1 && command -v apk >/dev/null 2>&1; then
  timeout 600 apk add --allow-untrusted /root/dzawrt-apps/*.apk </dev/null
  echo "apk rc=$?"
fi
if ls /root/dzawrt-apps/*.ipk >/dev/null 2>&1 && command -v opkg >/dev/null 2>&1; then
  timeout 600 opkg install /root/dzawrt-apps/*.ipk </dev/null
  echo "opkg rc=$?"
fi
# Core OpenClash dari gz tertanam (bila OpenClash dipilih).
if [ -f /root/dzawrt-apps/mihomo-linux-arm64-v1.19.35.gz ]; then
  mkdir -p /etc/openclash/core
  gunzip -c /root/dzawrt-apps/mihomo-linux-arm64-v1.19.35.gz > /etc/openclash/core/clash_meta.tmp \\
    && mv /etc/openclash/core/clash_meta.tmp /etc/openclash/core/clash_meta \\
    && chmod +x /etc/openclash/core/clash_meta
  echo "core openclash rc=$?"
fi
# Aktifkan service terpilih saja; tidak start paksa (belum ada profil).
for svc in nikki openclash tomato-tunnel tomato-tunnel-bot; do
  [ -x "/etc/init.d/$svc" ] && /etc/init.d/$svc enable
done
echo "== Selesai =="
} >> "$LOG" 2>&1
exit 0
'''

ADGUARD_DEFAULTS = '''#!/bin/sh
# AdGuard Home: dnsmasq tetap port 53, AdGuard di 127.0.0.1:5353
# sebagai upstream dnsmasq; work_dir persisten di /etc/adguardhome.
# Wizard AdGuard tetap perlu diatur: DNS port 5353, web UI 3000.
mkdir -p /etc/adguardhome/work
uci set adguardhome.config.work_dir='/etc/adguardhome/work' 2>/dev/null
uci commit adguardhome 2>/dev/null
uci set dhcp.@dnsmasq[0].noresolv='1' 2>/dev/null
uci -q del_list dhcp.@dnsmasq[0].server='127.0.0.1#5353'
uci add_list dhcp.@dnsmasq[0].server='127.0.0.1#5353'
uci commit dhcp 2>/dev/null
exit 0
'''


def truthy(value):
    return str(value).strip().lower() in ('true', 'on', '1', 'yes', 'ya')


def selected(argv):
    """Daftar pilihan dari argumen koma, atau env per aplikasi."""
    if len(argv) > 3 and argv[3] not in ('', '-'):
        picked = [p.strip() for p in argv[3].split(',') if p.strip()]
        bad = [p for p in picked if p not in APPS]
        if bad:
            raise SystemExit(f'Aplikasi tidak dikenal: {",".join(bad)} '
                             f'(pilih dari {",".join(APPS)})')
        return [a for a in APPS if a in picked]
    return [a for a in APPS if truthy(os.environ.get(a.upper(), 'false'))]


def plan(version, picked):
    """Rencana unduhan [(app, berkas, url, sha256)] sesuai pilihan."""
    ext = 'apk' if version.startswith('25.') else 'ipk'
    items = []
    if 'nikki' in picked and ext == 'apk':
        items += [('nikki',) + t for t in NIKKI]
    elif 'nikki' in picked:
        n, u, sha, members = NIKKI_TAR[version[:2]]
        items.append(('nikki-tar', n, u, sha, members))
    if 'openclash' in picked:
        items += [('openclash',) + t for t in
                  (OPENCLASH if ext == 'apk' else
                   [OPENCLASH_IPK, OPENCLASH[1]])]
    if 'tomato' in picked:
        items += [('tomato',) + t for t in TOMATO[ext]]
    return items


def check_branch(version, picked):
    """Nikki/OpenClash ada .ipk 23/24; modemdata .apk dilewati di sana."""
    return


def fetch(url):
    with urllib.request.urlopen(
            urllib.request.Request(url, headers=UA), timeout=300) as r:
        return r.read()


def main(argv):
    args = [a for a in argv[1:] if a != '--dry-run']
    dry = '--dry-run' in argv[1:]
    if len(args) < 2:
        print(__doc__)
        return 2
    version, overlay = args[0], pathlib.Path(args[1])
    picked = selected(['x', version, str(overlay)] + args[2:])
    check_branch(version, picked)
    items = plan(version, picked)
    print(f'Aplikasi terpilih: {",".join(picked) if picked else "(tidak ada)"}'
          f' + modemdata (selalu), format {version}')
    for item in items:
        app, name, url, sha = item[:4]
        print(f'{"RENCANA unduh" if dry else "Unduh"} [{app}] {name} '
              f'sha256={sha} dari {url}')
    modemdata = MODEMDATA if version.startswith('25.') else []
    if not modemdata:
        print('PERINGATAN: modemdata hanya .apk cabang 25, dilewati '
              f'untuk format {version} (tidak ada varian .ipk).')
    for name, sha in modemdata:
        print(f'{"RENCANA salin" if dry else "Salin"} [modemdata] {name} '
              f'sha256={sha} dari files/root/dzawrt-apps-vendor/')
    if 'adguard' in picked:
        print('AdGuard: package ImageBuilder adguardhome + '
              'luci-app-adguardhome + uci-defaults 97-dzawrt-adguard')
    if dry:
        print('Dry-run: tanpa jaringan, tidak ada berkas ditulis.')
        return 0
    dest = overlay / 'root/dzawrt-apps'
    dest.mkdir(parents=True, exist_ok=True)
    for item in items:
        app, name, url, sha = item[:4]
        data = fetch(url)
        digest = hashlib.sha256(data).hexdigest()
        if digest != sha:
            raise SystemExit(f'GAGAL: SHA256 {name} tidak cocok '
                             f'({digest} != {sha}); build berhenti.')
        if app == 'nikki-tar':
            with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
                isi = {m.name.lstrip('./'): m for m in tar.getmembers()}
                for nama, msha in item[4]:
                    if nama not in isi:
                        raise SystemExit(f'Anggota Nikki tidak ada: {nama}')
                    blob = tar.extractfile(isi[nama]).read()
                    if hashlib.sha256(blob).hexdigest() != msha:
                        raise SystemExit(f'SHA256 anggota Nikki {nama} tidak cocok')
                    (dest / nama).write_bytes(blob)
                    print(f'Nikki .ipk tertanam: {nama} sha256={msha}')
        else:
            (dest / name).write_bytes(data)
            print(f'Aplikasi tertanam: {name} sha256={digest}')
    for name, sha in modemdata:
        # Di repo vendor berupa teks base64 (*.apk.b64) agar snapshot
        # hanya UTF-8; decode + verifikasi SHA256 saat tanam.
        src = VENDOR / (name + '.b64')
        if not src.is_file():
            raise SystemExit(f'GAGAL: vendor modemdata tidak ada: {src}')
        data = base64.b64decode(''.join(src.read_text().split()), validate=True)
        digest = hashlib.sha256(data).hexdigest()
        if digest != sha:
            raise SystemExit(f'GAGAL: SHA256 vendor {name} tidak cocok '
                             f'({digest} != {sha}); build berhenti.')
        (dest / name).write_bytes(data)
        print(f'modemdata tertanam: {name} sha256={digest}')
    # Salinan vendor di overlay tidak perlu ikut ke image dua kali.
    shutil.rmtree(overlay / 'root/dzawrt-apps-vendor', ignore_errors=True)
    defaults = overlay / 'etc/uci-defaults'
    defaults.mkdir(parents=True, exist_ok=True)
    script = defaults / '99-zz-dzawrt-apps'
    script.write_text(INSTALL)
    script.chmod(0o755)
    if 'adguard' in picked:
        ag = defaults / '97-dzawrt-adguard'
        ag.write_text(ADGUARD_DEFAULTS)
        ag.chmod(0o755)
    print(f'{len(list(dest.iterdir()))} berkas aplikasi tertanam di '
          f'/root/dzawrt-apps + pemasang first-boot offline')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
