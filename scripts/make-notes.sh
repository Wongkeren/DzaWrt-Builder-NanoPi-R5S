#!/usr/bin/env bash
# Catatan Release NanoPi R5S DzaWrt, sederhana seperti STB HG680P:
# What's new + Pembaruan ringkas (core, aplikasi terpilih+versi,
# manajer modem, patch publik terbaru, boot pertama), pilihan
# centang persis, SHA256SUMS. Tanpa penjelasan panjang.
# Arg: sumber versi pkgver rootfs_mib manajer_modem pilihan
set -euo pipefail
SUMBER="$1"; VERSI="$2"; PKGVER="$3"; MIB="$4"; MODEM="${5:-wwand}"
PILIHAN="${6:-profil=umum,nikki=off,openclash=off,tomato=off,adguard=off,jarviswrt=off,panel_dzawrt=on,optimasi_starlink=off,tinyfilemanager=on,alat_tambahan=on,modemdata=selalu-25}"
if [ "$SUMBER" = official ]; then NAMA="OpenWrt Official"; else NAMA="ImmortalWrt"; fi
nilai() { printf '%s' "$PILIHAN" | tr ',' '\n' | sed -n "s/^$1=//p" | head -1; }
PROFIL="$(nilai profil)"; [ -n "$PROFIL" ] || PROFIL=umum
MODEMDATA="$(nilai modemdata)"; [ -n "$MODEMDATA" ] || MODEMDATA=selalu-25
centang() { # nama-tampil kunci
  if [ "$(nilai "$2")" = on ]; then printf -- '- [x] %s (`%s`)\n' "$1" "$2";
  else printf -- '- [ ] %s (`%s`)\n' "$1" "$2"; fi
}
if [ "$PROFIL" = starlink ]; then MODEM_TEKS="none (Starlink profile)"
elif [ "$MODEM" = modemmanager ]; then MODEM_TEKS="ModemManager"
else MODEM_TEKS="wwand"; fi
# Versi aplikasi dari katalog inject-apps.py, biar selalu akurat
# sesudah cek update otomatis tiap run.
KATALOG="$(dirname "$0")/inject-apps.py"
versi_app() { grep -oE "$1" "$KATALOG" 2>/dev/null | head -1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1; }
V_TOMATO="$(versi_app 'luci-app-tomato-tunnel_[0-9.]+')"
V_OPENCLASH="$(versi_app 'luci-app-openclash-[0-9.]+')"
V_MIHOMO="$(versi_app 'mihomo-linux-arm64-v[0-9.]+')"
V_NIKKI="$(versi_app 'luci-app-nikki-[0-9.]+')"
APPS_EN=""; APPS_ID=""
tambah_app() { # kunci teks
  if [ "$(nilai "$1")" = on ]; then
    APPS_EN="${APPS_EN:+$APPS_EN, }$2"
    APPS_ID="${APPS_ID:+$APPS_ID, }$2"
  fi
}
tambah_app dzatunnel "DzaTunnel (feed DzaWrt)"
tambah_app nikki "Nikki $V_NIKKI"
tambah_app openclash "OpenClash $V_OPENCLASH (mihomo $V_MIHOMO)"
tambah_app tomato "Tomato $V_TOMATO"
tambah_app adguard "AdGuard Home"
tambah_app jarviswrt "JarvisWrt"
# JarvisWrt otomatis menyertakan Tailscale + LuCI, tampilkan juga.
if [ "$(nilai tailscale)" = on ] || [ "$(nilai jarviswrt)" = on ]; then
  APPS_EN="${APPS_EN:+$APPS_EN, }Tailscale + LuCI"
  APPS_ID="${APPS_ID:+$APPS_ID, }Tailscale + LuCI"
fi
tambah_app panel_dzawrt "Panel DzaWrt"
tambah_app optimasi_starlink "Optimasi Starlink"
tambah_app tinyfilemanager "Tiny File Manager"
[ -n "$APPS_EN" ] || { APPS_EN="none"; APPS_ID="tidak ada"; }
# Kernel persis dari manifest ImageBuilder (DZAWRT_KERNEL); tanpa itu
# seri kernel cabangnya (25.12 = 6.12, 24.10 = 6.6).
KERNEL="${DZAWRT_KERNEL:-}"
if [ -z "$KERNEL" ]; then
  case "$VERSI" in 25.12*) KERNEL="6.12";; 24.10*) KERNEL="6.6";; *) KERNEL="-";; esac
fi
PATCH_PUBLIK="$(git rev-parse --short=7 HEAD 2>/dev/null || echo -)"
SUBJEK_PUBLIK="$(git log -1 --pretty=%s 2>/dev/null || echo -)"
cat <<EOF
# NanoPi R5S $PROFIL — $NAMA $VERSI

## What's new
- $NAMA $VERSI (kernel $KERNEL), rootfs $MIB MiB, modem manager: $MODEM_TEKS.
- Bundled apps: $APPS_EN. Embedded apps install offline on first boot; if there is no internet yet, installation retries by itself every 60 seconds up to 30 times.
- Latest public patch $PATCH_PUBLIK: $SUBJEK_PUBLIK.
- First boot: wait about 1-2 minutes, LAN ports eth1/eth2 give DHCP at 192.168.1.1, WAN is eth0. For eMMC via RKDevTool/maskrom, extract the .img.gz to .img first and write it at address 0x00000000.

## Pembaruan
- $NAMA $VERSI (kernel $KERNEL), rootfs $MIB MiB, manajer modem: $MODEM_TEKS.
- Aplikasi tertanam: $APPS_ID. Aplikasi tertanam terpasang offline pada boot pertama; bila internet belum ada, pemasangan dicoba lagi sendiri tiap 60 detik sampai 30 kali.
- Patch publik terbaru $PATCH_PUBLIK: $SUBJEK_PUBLIK.
- Boot pertama: tunggu sekitar 1-2 menit, port LAN eth1/eth2 memberi DHCP di 192.168.1.1, WAN eth0. Untuk eMMC lewat RKDevTool/maskrom, ekstrak .img.gz menjadi .img dulu lalu tulis di alamat 0x00000000.

## Selected options / Pilihan terpilih
- Profile / Profil: $PROFIL
- Source / Sumber: $NAMA $VERSI (package format $PKGVER)
- Rootfs: $MIB MiB
- Modem manager / Manajer modem: $MODEM_TEKS
- modemdata: $MODEMDATA
EOF
centang "DzaTunnel" dzatunnel
centang "Nikki" nikki
centang "OpenClash" openclash
centang "Tomato Tunnel + xray" tomato
centang "AdGuard Home" adguard
centang "JarvisWrt" jarviswrt
centang "Tailscale + LuCI" tailscale
centang "Panel DzaWrt" panel_dzawrt
centang "Optimasi Starlink" optimasi_starlink
centang "Tiny File Manager + PHP" tinyfilemanager
centang "Extra tools / Alat tambahan (htop/nano/parted/e2fsprogs/fdisk/lsblk/resize2fs/dosfstools)" alat_tambahan
cat <<'EOF'

## SHA256SUMS
- Checksums for the image files in this release are listed in `SHA256SUMS.txt`.
EOF
