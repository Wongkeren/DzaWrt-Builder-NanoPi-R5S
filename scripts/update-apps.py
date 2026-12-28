#!/usr/bin/env python3
"""Cek rilis terbaru aplikasi terpaku dan terapkan ke katalog
inject-apps.py sebelum build (Tomato, OpenClash, core mihomo),
sama aturan builder STB HG680P. Hash dihitung dari unduhan asli.
Gagal cek = katalog lama dipakai, build tidak berhenti.
Nikki/AdGuard/TinyFM mengikuti feed/rilis upstream."""
import hashlib, json, os, pathlib, re, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
TARGET = ROOT / 'scripts/inject-apps.py'
UA = {'User-Agent': 'DzaWrt-Builder/1.0'}
if os.environ.get('GH_TOKEN'):
    UA['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']


def latest(repo):
    req = urllib.request.Request(
        f'https://api.github.com/repos/{repo}/releases/latest', headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    return d['tag_name'].lstrip('v'), {a['name']: a['browser_download_url']
                                       for a in d['assets']}


def sha256_url(url):
    h = hashlib.sha256()
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def ganti_file(s, pola_nama, nama_baru, url):
    """Ganti nama file terpaku + hash 64-hex pertama sesudahnya."""
    lama = re.search(pola_nama, s)
    if not lama:
        print('tidak ditemukan:', pola_nama)
        return s
    h = sha256_url(url)
    s = s[:lama.start()] + nama_baru + s[lama.end():]
    sesudah = s[lama.start() + len(nama_baru):]
    sesudah, n = re.subn(r'[0-9a-f]{64}', h, sesudah, count=1)
    return s[:lama.start() + len(nama_baru)] + sesudah


def main():
    s = TARGET.read_text()
    try:
        v, aset = latest('dudul19/luci-app-tomato-tunnel')
        for nama, url in aset.items():
            if re.fullmatch(r'luci-app-tomato-tunnel_[\d.]+_aarch64_generic\.(apk|ipk)', nama):
                ext = nama.rsplit('.', 1)[1]
                s = ganti_file(s, r'luci-app-tomato-tunnel_[\d.]+_aarch64_generic\.' + ext,
                               nama, url)
            elif re.fullmatch(r'tomato-tunnel-xray_[\d.]+_aarch64_generic\.(apk|ipk)', nama):
                ext = nama.rsplit('.', 1)[1]
                s = ganti_file(s, r'tomato-tunnel-xray_[\d.]+_aarch64_generic\.' + ext,
                               nama, url)
        s = re.sub(r"(TOMATO_BASE = 'https://github\.com/dudul19/"
                   r"luci-app-tomato-tunnel/releases/download/v)[\d.]+(/')",
                   r'\g<1>' + v + r'\g<2>', s)
        print('Tomato', v)
    except Exception as e:
        print('Tomato cek gagal, pakai katalog lama:', e)
    try:
        v, aset = latest('vernesong/OpenClash')
        for nama, url in aset.items():
            if re.fullmatch(r'luci-app-openclash-[\d.]+\.apk', nama):
                s = ganti_file(s, r'luci-app-openclash-[\d.]+\.apk', nama, url)
            elif re.fullmatch(r'luci-app-openclash_[\d.]+_all\.ipk', nama):
                s = ganti_file(s, r'luci-app-openclash_[\d.]+_all\.ipk', nama, url)
        s = re.sub(r'download/v[\d.]+/luci-app-openclash-',
                   f'download/v{v}/luci-app-openclash-', s)
        s = re.sub(r'download/v[\d.]+/luci-app-openclash_',
                   f'download/v{v}/luci-app-openclash_', s)
        print('OpenClash', v)
    except Exception as e:
        print('OpenClash cek gagal, pakai katalog lama:', e)
    try:
        v, aset = latest('MetaCubeX/mihomo')
        nama = f'mihomo-linux-arm64-v{v}.gz'
        if nama in aset:
            s = ganti_file(s, r'mihomo-linux-arm64-v[\d.]+\.gz', nama, aset[nama])
            # Rujukan nama core di script installer ikut versi baru.
            s = re.sub(r'mihomo-linux-arm64-v[\d.]+\.gz', nama, s)
            s = re.sub(r'download/v[\d.]+/mihomo-linux-arm64',
                       f'download/v{v}/mihomo-linux-arm64', s)
        print('mihomo core', v)
    except Exception as e:
        print('mihomo cek gagal, pakai katalog lama:', e)
    TARGET.write_text(s)
    print('Katalog aplikasi siap.')


if __name__ == '__main__':
    main()
