#!/usr/bin/env python3
"""Tanam aplikasi pilihan ke overlay NanoPi R5S; unduhan terpaku SHA256.
Pemakaian: inject-apps.py [--dry-run] [--tanpa-modemdata] <pkgver> <overlay> [daftar]
AdGuard: inti via package ImageBuilder; LuCI resmi cabang 25, cabang 24 LuCI
AdGuard Home 24 buatan DzaWrt 1.0.2-r1 vendor .ipk tertanam; modemdata .apk 25 saja.
"""
import base64, hashlib, io, json, os, pathlib, re, shutil, sys, tarfile
import urllib.request

UA = {'User-Agent': 'DzaWrt-Builder/1.0'}
APPS = ('dzatunnel', 'nikki', 'openclash', 'tomato', 'adguard')
NIKKI_FEED = 'https://nikkinikki.pages.dev/openwrt-25.12/aarch64_generic/nikki/'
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
    # Core mihomo: diekstrak saat boot pertama ke /etc/openclash/core/clash_meta.
    ('mihomo-linux-arm64-v1.19.36.gz',
     'https://github.com/MetaCubeX/mihomo/releases/download/v1.19.36/mihomo-linux-arm64-v1.19.36.gz',
     '8ded8c0519e8c10cecdc0e41f1317e798c47947f7337c91a562600ab3ce60925'),
]

# Nikki .ipk 24: SHA256 tar + tiap .ipk terpaku.
NIKKI_TAR = {
    '24': ('nikki_aarch64_generic-openwrt-24.10.tar.gz',
           'https://github.com/nikkinikki-org/OpenWrt-nikki/releases/download/v1.27.0/nikki_aarch64_generic-openwrt-24.10.tar.gz',
           'ecc21db86a6dfbc80553c503739ba979c6f2df2e462564b850c1aabc4e14f905',
           [('luci-app-nikki_1.27.0-r1_all.ipk','09f85dfdcd4680b31bca426f789d4ef1f5e011a1d216b4d8a17c10cc03dd6bfd'),
            ('nikki_2026.12.12-r1_aarch64_generic.ipk','8698c56926bfb898c03b02048f8fe24a2396d01dd210cbada66546dd36a38959'),
            ('mihomo-meta_1.19.35_aarch64_generic.ipk','d525ffe3fedc9d818ed364f53ddeaea6f13b0b2faf4d8e2a07d16e99538649de')]),
}
OPENCLASH_IPK = ('luci-app-openclash_0.48.002_all.ipk',
    'https://github.com/vernesong/OpenClash/releases/download/v0.48.002/luci-app-openclash_0.48.002_all.ipk',
    'f3f0d0514553aea8d542c62dc52ac26d1f79dbda24204280f1cb8ea7fff71e9e')

TOMATO_BASE = 'https://github.com/dudul19/luci-app-tomato-tunnel/releases/download/v1.9.2/'
# xray tidak ikut rilis Tomato terbaru; tetap dari rilis terakhir yang memuatnya.
TOMATO_XRAY_BASE = 'https://github.com/dudul19/luci-app-tomato-tunnel/releases/download/v1.8.2/'
TOMATO = {
    'apk': [
        ('luci-app-tomato-tunnel_1.9.2_aarch64_generic.apk',
         TOMATO_BASE + 'luci-app-tomato-tunnel_1.9.2_aarch64_generic.apk',
         'cebbb38cfc3c46a9d68f6dbfae19fa9fb4adf96a8881044dd4461080dc8d8695'),
        ('tomato-tunnel-xray_26.11.9_aarch64_generic.apk',
         TOMATO_XRAY_BASE + 'tomato-tunnel-xray_26.11.9_aarch64_generic.apk',
         'b885972253f910aa28a2c068cc33097c074a5d1edfacea9a48d1475780af7d19'),
    ],
    'ipk': [
        ('luci-app-tomato-tunnel_1.9.2_aarch64_generic.ipk',
         TOMATO_BASE + 'luci-app-tomato-tunnel_1.9.2_aarch64_generic.ipk',
         '97bfe8451d33d9f40972c905227a8b27438456978f2299e07856d9667bed1c3c'),
        ('tomato-tunnel-xray_26.11.9_aarch64_generic.ipk',
         TOMATO_XRAY_BASE + 'tomato-tunnel-xray_26.11.9_aarch64_generic.ipk',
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
# LuCI AdGuard Home 24 buatan DzaWrt (repo LuCI-AdGuardHome-24) 1.0.2-r1:
# feed resmi 24 tidak punya luci-app-adguardhome, jadi .ipk vendor
# base64 di repo, SHA256 terpaku, terpasang offline saat boot pertama.
ADGUARD_LUCI_24 = ('luci-app-adguardhome_1.0.2-r1_all.ipk',
                   '3aaccaff475d5db5c0d5c27e5e8243e9790282a3f6b553b695365d7cff09025c')

INSTALL = '''#!/bin/sh
# Pasang aplikasi tertanam offline di latar belakang sesudah LuCI.
# Gagal -> exit bukan 0 dan penanda .installed tidak ditulis oleh
# init S99, jadi pemasangan dicoba lagi boot berikutnya. Exit code
# jujur ini tidak menggantung boot karena installer jalan di latar.
APPS_DIR="${DZAWRT_APPS_DIR:-/root/dzawrt-apps}"
LOG="${DZAWRT_APPS_LOG:-$APPS_DIR/install.log}"
INIT_DIR="${DZAWRT_INIT_DIR:-/etc/init.d}"
CORE_DIR="${DZAWRT_OPENCLASH_CORE_DIR:-/etc/openclash/core}"
mkdir -p "$APPS_DIR"
rc=0
{
echo "== Pasang aplikasi DzaWrt $(date) =="
found=0
if ls "$APPS_DIR"/*.apk >/dev/null 2>&1; then
  found=1
  if command -v apk >/dev/null 2>&1; then
    # Satu-satu, dua putaran: satu apk gagal tidak memblokir yang
    # lain, dan dependensi antar-apk tertanam (mis. luci-app-nikki
    # -> nikki -> mihomo-meta) terpasang di putaran kedua.
    for putaran in 1 2; do
      st=0
      for f in "$APPS_DIR"/*.apk; do
        timeout 600 apk add --allow-untrusted --force-non-repository "$f" </dev/null
        fst=$?; echo "pasang $f rc=$fst"; [ "$fst" = 0 ] || st=1
      done
      [ "$st" = 0 ] && break
    done
  else
    echo "GAGAL: ada berkas .apk tetapi perintah apk tidak ditemukan"
    st=1
  fi
  echo "apk rc=$st"
  [ "$st" = 0 ] || rc=1
fi
if ls "$APPS_DIR"/*.ipk >/dev/null 2>&1; then
  found=1
  if command -v opkg >/dev/null 2>&1; then
    for putaran in 1 2; do
      st=0
      for f in "$APPS_DIR"/*.ipk; do
        timeout 600 opkg install "$f" </dev/null
        fst=$?; echo "pasang $f rc=$fst"; [ "$fst" = 0 ] || st=1
      done
      [ "$st" = 0 ] && break
    done
  else
    echo "GAGAL: ada berkas .ipk tetapi perintah opkg tidak ditemukan"
    st=1
  fi
  echo "opkg rc=$st"
  [ "$st" = 0 ] || rc=1
fi
if [ -f "$APPS_DIR/mihomo-linux-arm64-v1.19.36.gz" ]; then
  found=1
  mkdir -p "$CORE_DIR" && \\
    timeout 120 gunzip -c "$APPS_DIR/mihomo-linux-arm64-v1.19.36.gz" </dev/null > "$CORE_DIR/clash_meta.tmp" && \\
    mv "$CORE_DIR/clash_meta.tmp" "$CORE_DIR/clash_meta" && \\
    chmod +x "$CORE_DIR/clash_meta"
  st=$?
  echo "core openclash rc=$st"
  [ "$st" = 0 ] || rc=1
fi
# Tanpa berkas aplikasi berarti pilihan terpilih memang dipasang
# lewat ImageBuilder (mis. inti AdGuard Home), bukan kegagalan.
[ "$found" = 1 ] || echo "tidak ada berkas aplikasi tertanam untuk dipasang offline"
# Aktifkan service terpilih saja; tidak start paksa (belum ada profil).
for svc in nikki openclash tomato-tunnel tomato-tunnel-bot; do
  if [ -x "$INIT_DIR/$svc" ]; then
    timeout 30 "$INIT_DIR/$svc" enable </dev/null
    st=$?
    echo "enable $svc rc=$st"
    [ "$st" = 0 ] || rc=1
  fi
done
echo "== Selesai rc=$rc =="
} >> "$LOG" 2>&1
exit "$rc"
'''

# Installer jalan init S99 latar belakang sesudah network/LuCI,
# BUKAN uci-defaults/S10boot (postinst menggantung di sana membuat
# LAN/LuCI tidak naik). Gagal dicoba lagi boot berikutnya.
INIT_APPS = """#!/bin/sh /etc/rc.common
START=99
STOP=10
start() {
  marker="${DZAWRT_FIRSTBOOT_MARKER:-/root/dzawrt-apps/.installed}"
  installer="${DZAWRT_FIRSTBOOT_INSTALLER:-/usr/libexec/dzawrt-firstboot-apps}"
  log="${DZAWRT_FIRSTBOOT_LOG:-/root/dzawrt-apps/install.log}"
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
      echo "== Installer aplikasi DzaWrt gagal rc=$rc $(date); penanda .installed tidak ditulis, dicoba lagi boot berikutnya ==" >> "$log" 2>/dev/null
    fi
    exit "$rc"
  ) </dev/null >/dev/null 2>&1 &
  return 0
}
"""

# Saklar AdGuard Home di LuCI (Services > AdGuard On/Off): halaman
# resmi hanya menampilkan status, tidak ada tombol matikan/hidupkan.
ADGUARD_TOGGLE_HELPER = '''#!/bin/sh
# dzawrt-adguard-toggle enable|disable|status
INIT="${DZAWRT_AGH_INIT:-/etc/init.d/adguardhome}"
GUARD="${DZAWRT_AGH_GUARD_BIN:-/usr/libexec/dzawrt-adguard-dns-guard}"
case "$1" in
  enable)
    "$INIT" enable </dev/null >/dev/null 2>&1
    "$INIT" start </dev/null >/dev/null 2>&1
    echo enabled ;;
  disable)
    "$INIT" stop </dev/null >/dev/null 2>&1
    "$INIT" disable </dev/null >/dev/null 2>&1
    # Lepas redirect DNS dnsmasq sekarang juga, jangan tunggu monitor.
    [ -x "$GUARD" ] && timeout 15 "$GUARD" release </dev/null >/dev/null 2>&1
    echo disabled ;;
  status)
    if pidof AdGuardHome >/dev/null 2>&1; then echo running; else echo stopped; fi
    if [ -e /etc/rc.d/S*adguardhome ] || ls /etc/rc.d/S*adguardhome >/dev/null 2>&1; then
      echo enabled
    else
      echo disabled
    fi ;;
  *) echo "pakai: $0 enable|disable|status" >&2; exit 1 ;;
esac
'''
ADGUARD_TOGGLE_MENU = """{
  "admin/services/adguardhome-toggle": {
    "title": "AdGuard On/Off",
    "order": 61,
    "action": { "type": "view", "path": "adguardhome/toggle" },
    "depends": { "acl": [ "luci-app-adguardhome-toggle" ] }
  }
}
"""
ADGUARD_TOGGLE_ACL = """{
  "luci-app-adguardhome-toggle": {
    "description": "Saklar AdGuard Home DzaWrt",
    "read": { "file": { "/usr/libexec/dzawrt-adguard-toggle": [ "exec" ] } },
    "write": { "file": { "/usr/libexec/dzawrt-adguard-toggle": [ "exec" ] } }
  }
}
"""
ADGUARD_TOGGLE_VIEW = '''\'use strict\';
\'require fs\';
\'require ui\';
\'require view\';
return view.extend({
  load: function() {
    return fs.exec(\'/usr/libexec/dzawrt-adguard-toggle\', [\'status\'])
      .then(function(res) { return (res.stdout || \'\').trim().split(\'\\n\'); })
      .catch(function() { return [\'stopped\', \'disabled\']; });
  },
  render: function(status) {
    var running = status[0] === \'running\';
    var enabled = status[1] === \'enabled\';
    function aksi(cmd) {
      return fs.exec(\'/usr/libexec/dzawrt-adguard-toggle\', [cmd])
        .then(function() { window.location.reload(); })
        .catch(function(e) { ui.addNotification(null, E(\'p\', e.message)); });
    }
    return E(\'div\', { \'class\': \'cbi-map\' }, [
      E(\'h2\', _(\'AdGuard Home On/Off\')),
      E(\'div\', { \'class\': \'cbi-section\' }, [
        E(\'p\', _(\'Status: \') + (running ? _(\'Running\') : _(\'Not running\'))
          + \' / \' + (enabled ? _(\'Enabled at boot\') : _(\'Disabled at boot\'))),
        E(\'p\', _(\'Disable stops AdGuard Home, prevents it starting at boot, and releases the DNS redirect so clients keep working.\')),
        E(\'button\', {
          \'class\': \'btn cbi-button cbi-button-apply\',
          \'click\': function() { return aksi(\'enable\'); }
        }, _(\'Enable\')),
        \' \',
        E(\'button\', {
          \'class\': \'btn cbi-button cbi-button-negative\',
          \'click\': function() { return aksi(\'disable\'); }
        }, _(\'Disable\'))
      ])
    ]);
  }
});
'''

ADGUARD_DEFAULTS = '''#!/bin/sh
# Boot pertama: dnsmasq TIDAK diarahkan ke AdGuard 127.0.0.1#5353
# sebelum wizard selesai dan listener menjawab. Penjaga
# dzawrt-adguard-dns-guard yang memasang redirect itu sesudah
# terkonfigurasi dan probe DNS menjawab, dan melepasnya bersih
# bila AdGuard mati. Wizard: DNS port 5353, web UI port 3000.
mkdir -p /etc/adguardhome/work
uci set adguardhome.config.work_dir='/etc/adguardhome/work' 2>/dev/null
uci commit adguardhome 2>/dev/null
# Bersihkan redirect basi dari image lama agar DNS boot pertama
# kembali ke upstream WAN sampai AdGuard benar-benar siap.
uci -q del_list dhcp.@dnsmasq[0].server='127.0.0.1#5353'
if [ -z "$(uci -q get dhcp.@dnsmasq[0].server 2>/dev/null)" ]; then
  uci -q delete dhcp.@dnsmasq[0].noresolv
fi
uci commit dhcp 2>/dev/null
exit 0
'''

# Penjaga DNS AdGuard Home: satu-satunya yang boleh mengarahkan
# dnsmasq ke 127.0.0.1#5353, dan hanya sesudah YAML terkonfigurasi
# (wizard selesai, dns port 5353) serta listener menjawab probe DNS
# nyata berbatas waktu. Bila AdGuard mati/tidak menjawab, redirect
# dilepas bersih dan DNS kembali ke upstream WAN lewat dnsmasq.
ADGUARD_GUARD = r'''#!/bin/sh
# Penjaga DNS AdGuard Home DzaWrt.
# Mode: once (sekali periksa, lepas/pasang langsung), monitor
# (periksa berkala di latar belakang), release (lepas redirect).
UCI="${DZAWRT_AGH_UCI:-uci}"
PORT="${DZAWRT_AGH_PORT:-5353}"
SERVER="127.0.0.1#$PORT"
LOG="${DZAWRT_AGH_LOG:-/root/dzawrt-adguard-dns.log}"
STATE="${DZAWRT_AGH_STATE:-/tmp/dzawrt-adguard-dns-guard.fails}"
PROBE_TIMEOUT="${DZAWRT_AGH_PROBE_TIMEOUT:-3}"
INTERVAL="${DZAWRT_AGH_INTERVAL:-20}"
FAIL_LIMIT="${DZAWRT_AGH_FAIL_LIMIT:-3}"
DNSMASQ_INIT="${DZAWRT_AGH_DNSMASQ_INIT:-/etc/init.d/dnsmasq}"
NC="${DZAWRT_AGH_NC:-nc}"

log() { echo "$(date) penjaga-dns-adguard: $*" >> "$LOG" 2>/dev/null || true; }
uci_get() { timeout 5 "$UCI" -q get "$1" </dev/null 2>/dev/null; }
uci_write() { timeout 5 "$UCI" "$@" </dev/null >/dev/null 2>&1; }

yaml_path() {
  if [ -n "${DZAWRT_AGH_YAML:-}" ]; then echo "$DZAWRT_AGH_YAML"; return; fi
  p="$(uci_get adguardhome.config.config)"
  if [ -n "$p" ]; then echo "$p"; else echo /etc/adguardhome.yaml; fi
}

configured() {
  y="$(yaml_path)"
  [ -s "$y" ] || return 1
  # Wizard selesai menulis YAML berisi bagian dns dengan port
  # tujuan. Port lain berarti pengguna memilih port DNS sendiri;
  # dnsmasq tidak diarahkan ke port yang tidak dipakai AdGuard.
  awk -v want="$PORT" '
    /^dns:[[:space:]]*$/ { indns=1; next }
    /^[^[:space:]#]/ { indns=0 }
    indns && /^[[:space:]]+port:[[:space:]]*[0-9]+/ {
      v=$0; sub(/^[^:]*:[[:space:]]*/, "", v); sub(/[^0-9].*$/, "", v)
      if (v == want) found=1
    }
    END { exit(found ? 0 : 1) }
  ' "$y" 2>/dev/null
}

listener_bound() {
  hex="$(printf '%04X' "$PORT" 2>/dev/null)" || return 1
  # /proc/net/udp kolom local_address IP:PORT heksadesimal,
  # state 07 berarti socket UDP terikat menunggu query.
  awk -v p=":$hex" '$2 ~ p"$" && $4 == "07" { found=1 }
    END { exit(found ? 0 : 1) }' \
    /proc/net/udp /proc/net/udp6 2>/dev/null
}

probe() {
  if ! command -v "$NC" >/dev/null 2>&1; then
    # Tanpa nc, socket UDP terikat bukti terbaik yang tersedia.
    listener_bound
    return $?
  fi
  # Query DNS A example.com lewat TCP port AdGuard (listener DNS
  # yang sama melayani UDP+TCP), id 0x1234, awalan panjang 29.
  # Jawaban apa pun, termasuk SERVFAIL saat upstream mati,
  # membuktikan listener menjawab. Berbatas waktu keras.
  bytes="$(printf '\000\035\022\064\001\000\000\001\000\000\000\000\000\000\007example\003com\000\000\001\000\001' \
    | timeout "$PROBE_TIMEOUT" "$NC" -w "$PROBE_TIMEOUT" 127.0.0.1 "$PORT" 2>/dev/null \
    | head -c 14 | wc -c | tr -d ' ')"
  [ "${bytes:-0}" -ge 14 ] 2>/dev/null
}

redirect_present() {
  case " $(uci_get 'dhcp.@dnsmasq[0].server') " in
    *" $SERVER "*) return 0 ;;
    *) return 1 ;;
  esac
}

reload_dnsmasq() {
  # Hanya reload bila dnsmasq sudah jalan; sebelum itu dnsmasq
  # membaca konfigurasi baru saat start berikutnya.
  if [ -n "${DZAWRT_AGH_FORCE_RELOAD:-}" ] || pidof dnsmasq >/dev/null 2>&1; then
    timeout 15 "$DNSMASQ_INIT" reload </dev/null >/dev/null 2>&1
    return $?
  fi
  return 0
}

apply_redirect() {
  changed=0
  if ! redirect_present; then
    uci_write add_list "dhcp.@dnsmasq[0].server=$SERVER" || return 1
    changed=1
  fi
  if [ "$(uci_get 'dhcp.@dnsmasq[0].noresolv')" != 1 ]; then
    uci_write set 'dhcp.@dnsmasq[0].noresolv=1' || return 1
    changed=1
  fi
  [ "$changed" = 1 ] || return 0
  uci_write commit dhcp || return 1
  reload_dnsmasq || return 1
  log "AdGuard terkonfigurasi dan menjawab di $SERVER; dnsmasq diarahkan ke AdGuard"
}

release_redirect() {
  changed=0
  if redirect_present; then
    uci_write -q del_list "dhcp.@dnsmasq[0].server=$SERVER" || return 1
    changed=1
  fi
  # noresolv hanya dilepas bila tidak ada server manual lain yang
  # memang sengaja dipakai pengguna tanpa upstream WAN.
  if [ -z "$(uci_get 'dhcp.@dnsmasq[0].server')" ] && \
     [ "$(uci_get 'dhcp.@dnsmasq[0].noresolv')" = 1 ]; then
    uci_write -q delete 'dhcp.@dnsmasq[0].noresolv' || return 1
    changed=1
  fi
  [ "$changed" = 1 ] || return 0
  uci_write commit dhcp || return 1
  reload_dnsmasq || return 1
  log "redirect $SERVER dilepas bersih; DNS kembali ke upstream WAN lewat dnsmasq"
}

check_once() {
  # $1 = hysteresis: 1 berarti socket terikat tetapi belum menjawab
  # ditoleransi beberapa siklus monitor sebelum redirect dilepas,
  # agar restart singkat AdGuard tidak membuat DNS berayun.
  if configured && probe; then
    rm -f "$STATE" 2>/dev/null
    if apply_redirect; then return 0; fi
    log "GAGAL memasang redirect $SERVER; dicoba lagi siklus berikutnya"
    return 1
  fi
  if [ "${1:-0}" = 1 ] && configured && listener_bound && redirect_present; then
    fails=0
    [ -f "$STATE" ] && fails="$(cat "$STATE" 2>/dev/null)"
    case "$fails" in ''|*[!0-9]*) fails=0 ;; esac
    fails=$((fails + 1))
    echo "$fails" > "$STATE" 2>/dev/null
    if [ "$fails" -lt "$FAIL_LIMIT" ]; then
      log "AdGuard terikat di port $PORT tetapi belum menjawab probe ($fails/$FAIL_LIMIT); redirect dipertahankan sementara"
      return 1
    fi
    log "AdGuard tidak menjawab probe $FAIL_LIMIT kali beruntun; redirect dilepas"
  fi
  rm -f "$STATE" 2>/dev/null
  release_redirect || log "GAGAL melepas redirect $SERVER; dicoba lagi siklus berikutnya"
  return 1
}

case "${1:-once}" in
  once)
    check_once 0
    # Exit 0 hanya bila redirect terpasang dan AdGuard menjawab;
    # keadaan aman tanpa redirect adalah exit 1 yang jujur.
    ;;
  release)
    rm -f "$STATE" 2>/dev/null
    release_redirect
    ;;
  monitor)
    trap 'exit 0' TERM INT
    cycles="${DZAWRT_AGH_MONITOR_CYCLES:-0}"
    n=0
    while :; do
      check_once 1
      n=$((n + 1))
      [ "$cycles" != 0 ] && [ "$n" -ge "$cycles" ] && break
      sleep "$INTERVAL" &
      wait $!
    done
    ;;
  *)
    echo "Pemakaian: $0 once|monitor|release" >&2
    exit 2
    ;;
esac
'''

ADGUARD_GUARD_INIT = """#!/bin/sh /etc/rc.common
# Penjaga DNS AdGuard Home DzaWrt. START=18 membersihkan redirect
# basi sebelum dnsmasq (S19) membaca konfigurasi, lalu monitor
# latar belakang memasang redirect hanya sesudah wizard selesai
# dan listener AdGuard menjawab, serta melepasnya bila mati.
START=18
STOP=10
USE_PROCD=1
GUARD="${DZAWRT_AGH_GUARD_BIN:-/usr/libexec/dzawrt-adguard-dns-guard}"
start_service() {
  timeout 15 "$GUARD" once </dev/null >/dev/null 2>&1
  procd_open_instance
  procd_set_param command "$GUARD" monitor
  procd_set_param respawn 3600 5 5
  procd_set_param stdout 0
  procd_set_param stderr 0
  procd_close_instance
}
stop_service() {
  timeout 15 "$GUARD" release </dev/null >/dev/null 2>&1
}
"""


# DzaTunnel: dari feed/release package builder DzaWrt sendiri (bukan
# Nikki), selalu versi terbaru yang terbit, SHA256 dari digest asset
# GitHub diverifikasi saat unduh. Cabang 25 dari release feed tetap
# dzawrt-feed-25.12; cabang 24 .ipk dari release package 24 terbaru.
DZAWRT_FEED_URL = ('https://github.com/Wongkeren/'
                   'DzaWrt-Builder-Package-OpenWrt/releases/download/'
                   'dzawrt-feed-25.12/packages.adb')
DZAWRT_PKG_REPO = 'Wongkeren/DzaWrt-Builder-Package-OpenWrt'


def _gh_assets(tag=None):
    import os
    headers = dict(UA)
    token = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if token:
        headers['Authorization'] = 'Bearer ' + token
    if tag:
        urls = [f'https://api.github.com/repos/{DZAWRT_PKG_REPO}'
                f'/releases/tags/{tag}']
    else:
        urls = [f'https://api.github.com/repos/{DZAWRT_PKG_REPO}'
                '/releases?per_page=30']
    for url in urls:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.load(r)
        for rel in ([data] if tag else data):
            yield rel.get('assets') or []


def dzatunnel_items(version):
    """[(file, url, sha256)] dzatunnel + mihomo-meta terbaru kita."""
    if version.startswith('25.'):
        pola = (re.compile(r'^dzatunnel-[\d.]+-r\d+\.apk$'),
                re.compile(r'^mihomo-meta-[\d.]+-r\d+\.apk$'))
        sumber = _gh_assets('dzawrt-feed-25.12')
    else:
        pola = (re.compile(r'^dzatunnel_[\d.]+-r\d+_all\.ipk$'),
                re.compile(r'^mihomo-meta_[\d.]+-r\d+_aarch64_generic\.ipk$'))
        sumber = _gh_assets()
    for assets in sumber:
        pilih = []
        for rx in pola:
            cocok = [a for a in assets if rx.match(a.get('name', ''))]
            if cocok:
                a = sorted(cocok, key=lambda x: x['name'])[-1]
                sha = (a.get('digest') or '').removeprefix('sha256:')
                if not re.fullmatch(r'[0-9a-f]{64}', sha):
                    sys.exit(f"Digest SHA256 asset {a['name']} tidak ada")
                pilih.append((a['name'], a['browser_download_url'], sha))
        if len(pilih) == 2:
            return pilih
    sys.exit('dzatunnel + mihomo-meta tidak ditemukan di release '
             'package builder DzaWrt')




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
    if 'dzatunnel' in picked:
        items.append(('dzatunnel-feed', 'dzatunnel+mihomo-meta',
                      DZAWRT_FEED_URL, 'dari-feed'))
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
    """Nikki/OpenClash ada .ipk 24, .apk 25; modemdata .apk dilewati di 24."""
    return


def fetch(url):
    with urllib.request.urlopen(
            urllib.request.Request(url, headers=UA), timeout=300) as r:
        return r.read()


def main(argv):
    args = [a for a in argv[1:] if a not in ('--dry-run', '--tanpa-modemdata')]
    dry = '--dry-run' in argv[1:]
    tanpa_modemdata = '--tanpa-modemdata' in argv[1:]
    if len(args) < 2:
        print(__doc__)
        return 2
    version, overlay = args[0], pathlib.Path(args[1])
    picked = selected(['x', version, str(overlay)] + args[2:])
    check_branch(version, picked)
    items = plan(version, picked)
    print(f'Aplikasi terpilih: {",".join(picked) if picked else "(tidak ada)"}'
          f' + modemdata ({"dilewati profil starlink" if tanpa_modemdata else "selalu"}), format {version}')
    for item in items:
        app, name, url, sha = item[:4]
        print(f'{"RENCANA unduh" if dry else "Unduh"} [{app}] {name} '
              f'sha256={sha} dari {url}')
    modemdata = MODEMDATA if version.startswith('25.') and not tanpa_modemdata else []
    if not modemdata and not tanpa_modemdata:
        print('PERINGATAN: modemdata hanya .apk cabang 25, dilewati '
              f'untuk format {version} (tidak ada varian .ipk).')
    for name, sha in modemdata:
        print(f'{"RENCANA salin" if dry else "Salin"} [modemdata] {name} '
              f'sha256={sha} dari files/root/dzawrt-apps-vendor/')
    if 'adguard' in picked and version.startswith('25.'):
        print('AdGuard: package ImageBuilder adguardhome + '
              'luci-app-adguardhome resmi + uci-defaults 97-dzawrt-adguard '
              '+ penjaga DNS dzawrt-adguard-dns-guard (redirect dnsmasq '
              'ke 127.0.0.1#5353 hanya sesudah wizard selesai dan '
              'listener menjawab)')
    elif 'adguard' in picked:
        print('AdGuard: package ImageBuilder adguardhome + LuCI AdGuard '
              f'Home 24 DzaWrt {ADGUARD_LUCI_24[0]} vendor tertanam '
              f'sha256={ADGUARD_LUCI_24[1]} + uci-defaults 97-dzawrt-adguard '
              '+ penjaga DNS dzawrt-adguard-dns-guard (redirect dnsmasq '
              'ke 127.0.0.1#5353 hanya sesudah wizard selesai dan '
              'listener menjawab)')
    if dry:
        print('Dry-run: tanpa jaringan, tidak ada berkas ditulis.')
        return 0
    dest = overlay / 'root/dzawrt-apps'
    dest.mkdir(parents=True, exist_ok=True)
    for item in items:
        if item[0] == 'dzatunnel-feed':
            for n, u, s in dzatunnel_items(version):
                data = fetch(u)
                if hashlib.sha256(data).hexdigest() != s:
                    raise SystemExit(f'GAGAL: SHA256 {n} tidak cocok')
                (dest / n).write_bytes(data)
                print(f'DzaTunnel tertanam: {n} sha256={s}')
            continue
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
        # Vendor .b64 di repo; decode + verifikasi SHA256.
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
    if 'adguard' in picked and not version.startswith('25.'):
        name, sha = ADGUARD_LUCI_24
        src = VENDOR / (name + '.b64')
        if not src.is_file():
            raise SystemExit(f'GAGAL: vendor LuCI AdGuard Home 24 tidak ada: {src}')
        data = base64.b64decode(''.join(src.read_text().split()), validate=True)
        digest = hashlib.sha256(data).hexdigest()
        if digest != sha:
            raise SystemExit(f'GAGAL: SHA256 vendor {name} tidak cocok '
                             f'({digest} != {sha}); build berhenti.')
        (dest / name).write_bytes(data)
        print(f'LuCI AdGuard Home 24 DzaWrt tertanam: {name} sha256={digest}')
    if 'dzatunnel' in picked and version.startswith('25.'):
        feed = overlay / 'etc/apk/repositories.d/customfeeds.list'
        feed.parent.mkdir(parents=True, exist_ok=True)
        lama = feed.read_text() if feed.is_file() else ''
        if DZAWRT_FEED_URL not in lama:
            feed.write_text(lama + DZAWRT_FEED_URL + '\n')
    shutil.rmtree(overlay / 'root/dzawrt-apps-vendor', ignore_errors=True)
    defaults = overlay / 'etc/uci-defaults'
    defaults.mkdir(parents=True, exist_ok=True)
    script = overlay / 'usr/libexec/dzawrt-firstboot-apps'
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(INSTALL)
    script.chmod(0o755)
    initf = overlay / 'etc/init.d/dzawrt-firstboot-apps'
    initf.parent.mkdir(parents=True, exist_ok=True)
    initf.write_text(INIT_APPS)
    initf.chmod(0o755)
    rcd = overlay / 'etc/rc.d'
    rcd.mkdir(parents=True, exist_ok=True)
    link = rcd / 'S99dzawrt-firstboot-apps'
    link.unlink(missing_ok=True)
    link.symlink_to('../init.d/dzawrt-firstboot-apps')
    if 'adguard' in picked:
        ag = defaults / '97-dzawrt-adguard'
        ag.write_text(ADGUARD_DEFAULTS)
        ag.chmod(0o755)
        guard = overlay / 'usr/libexec/dzawrt-adguard-dns-guard'
        guard.write_text(ADGUARD_GUARD)
        guard.chmod(0o755)
        ginit = overlay / 'etc/init.d/dzawrt-adguard-dns-guard'
        ginit.write_text(ADGUARD_GUARD_INIT)
        ginit.chmod(0o755)
        glink = rcd / 'S18dzawrt-adguard-dns-guard'
        glink.unlink(missing_ok=True)
        glink.symlink_to('../init.d/dzawrt-adguard-dns-guard')
        # Saklar AdGuard On/Off di LuCI.
        helper = overlay / 'usr/libexec/dzawrt-adguard-toggle'
        helper.write_text(ADGUARD_TOGGLE_HELPER)
        helper.chmod(0o755)
        menu = overlay / 'usr/share/luci/menu.d/luci-app-adguardhome-toggle.json'
        menu.parent.mkdir(parents=True, exist_ok=True)
        menu.write_text(ADGUARD_TOGGLE_MENU)
        acl = overlay / 'usr/share/rpcd/acl.d/luci-app-adguardhome-toggle.json'
        acl.parent.mkdir(parents=True, exist_ok=True)
        acl.write_text(ADGUARD_TOGGLE_ACL)
        view = overlay / 'www/luci-static/resources/view/adguardhome/toggle.js'
        view.parent.mkdir(parents=True, exist_ok=True)
        view.write_text(ADGUARD_TOGGLE_VIEW)
    print(f'{len(list(dest.iterdir()))} berkas aplikasi tertanam di '
          f'/root/dzawrt-apps + pemasang boot pertama offline')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
