#!/usr/bin/env bash
# Catatan Release NanoPi R5S DzaWrt: hanya pembaruan perangkat.
# Format: judul perangkat+profil+versi, What's new (Inggris),
# Pembaruan (Indonesia, isi sama), pilihan centang persis, SHA256SUMS.
# Tanpa tautan unduhan di badan catatan dan tanpa baris dobel.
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
if [ "$PROFIL" = starlink ]; then
  MODEM_TEKS="none (Starlink profile)"
  BARU_MODEM="- The Starlink profile includes USB phone tethering (RNDIS/CDC-Ether) and leaves the modem manager and modemdata out of the image."
  BARU_MODEM_ID="- Profil Starlink menyertakan tethering HP lewat USB (RNDIS/CDC-Ether) dan tidak menyertakan manajer modem serta modemdata di dalam image."
elif [ "$MODEM" = modemmanager ]; then
  MODEM_TEKS="ModemManager"
  BARU_MODEM="- ModemManager auto-fix detects USB modems on the QMI/MBIM/NCM network path and runs the USB mode cleaner automatically, so the modem comes up on its network interface instead of falling back to PPP."
  BARU_MODEM_ID="- Auto-fix ModemManager mendeteksi modem USB pada jalur jaringan QMI/MBIM/NCM dan menjalankan pembersih mode USB secara otomatis, sehingga modem aktif pada antarmuka jaringannya dan tidak jatuh ke PPP."
else
  MODEM_TEKS="wwand"
  BARU_MODEM="- wwand is embedded for offline first-boot installation, with USB path auto-fix and the USB mode cleaner active automatically, so the modem is detected without manual setup after flashing."
  BARU_MODEM_ID="- wwand tertanam untuk pemasangan offline pada boot pertama, dengan auto-fix jalur USB dan pembersih mode USB yang aktif otomatis, sehingga modem terdeteksi tanpa pengaturan manual sesudah flash."
fi
cat <<EOF
# NanoPi R5S $PROFIL — $NAMA $VERSI

## What's new
- Boot fix: first-boot installation of the selected apps and packages now runs in the background after the network and LuCI are up, with a lock and a hard timeout, and a failed installation is retried on the next boot. This keeps the installation process from holding up boot, LAN, and LuCI.
- Tiny File Manager + PHP and the extra tools now follow their checkboxes exactly; anything left unchecked is left out of the rootfs, keeping the image lighter.
$BARU_MODEM
- The selected apps and DzaWrt packages are embedded in the image and install offline on first boot, exactly as selected below.

## Pembaruan
- Perbaikan boot: pemasangan aplikasi dan package terpilih pada boot pertama sekarang berjalan di latar belakang sesudah jaringan dan LuCI naik, dengan kunci pengaman dan batas waktu keras, dan pemasangan yang gagal dicoba lagi pada boot berikutnya. Cara ini membuat proses pemasangan tidak menahan boot, LAN, dan LuCI.
- Tiny File Manager + PHP dan alat tambahan sekarang mengikuti centangnya persis; yang tidak dicentang tidak masuk rootfs, sehingga image lebih ringan.
$BARU_MODEM_ID
- Aplikasi terpilih dan package DzaWrt tertanam di dalam image dan terpasang offline pada boot pertama, persis seperti pilihan di bawah ini.

## Selected options / Pilihan terpilih
- Profile / Profil: $PROFIL
- Source / Sumber: $NAMA $VERSI (package format $PKGVER)
- Rootfs: $MIB MiB
- Modem manager / Manajer modem: $MODEM_TEKS
- modemdata: $MODEMDATA
EOF
centang "Nikki" nikki
centang "OpenClash" openclash
centang "Tomato Tunnel + xray" tomato
centang "AdGuard Home" adguard
centang "JarvisWrt" jarviswrt
centang "Panel DzaWrt" panel_dzawrt
centang "Optimasi Starlink" optimasi_starlink
centang "Tiny File Manager + PHP" tinyfilemanager
centang "Extra tools / Alat tambahan (htop/nano/parted/e2fsprogs/fdisk/lsblk/resize2fs/dosfstools)" alat_tambahan
cat <<'EOF'

## SHA256SUMS
- Checksums for the image files in this release are listed in `SHA256SUMS.txt`.
EOF
