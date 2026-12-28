#!/bin/sh /etc/rc.common
# Installer wwand init S99 latar belakang sesudah network/LuCI,
# bukan uci-defaults/S10boot. flock berbatas waktu: tiga installer
# berbagi satu lock dan tiap installer dibatasi timeout keras 900
# detik, jadi antre terlama yang wajar dua installer penuh.
# flock -o menutup fd lock sebelum installer jalan, sehingga anak
# installer yang menggantung tidak mewarisi fd dan tidak mengunci
# installer boot berikutnya. Gagal lock/installer: penanda
# .installed tidak ditulis, log jujur, dicoba lagi boot berikutnya
# tanpa menahan boot ini.
START=99
STOP=10
start() {
  marker="${DZAWRT_FIRSTBOOT_MARKER:-/root/wwand-packages/.installed}"
  installer="${DZAWRT_FIRSTBOOT_INSTALLER:-/usr/libexec/dzawrt-firstboot-wwand}"
  log="${DZAWRT_FIRSTBOOT_LOG:-/root/wwand-install.log}"
  [ -f "$marker" ] && return 0
  (
    mkdir -p "$(dirname "$marker")" 2>/dev/null
    # Gagal (mis. belum ada internet) dicoba lagi tiap 60 detik
    # sampai 30 kali di boot yang sama, tanpa menunggu boot
    # berikutnya; lock dilepas di antara percobaan.
    percobaan=1
    while :; do
    flock -w "${DZAWRT_FIRSTBOOT_LOCK_WAIT:-1920}" -E 75 -o \
      "${DZAWRT_FIRSTBOOT_LOCK:-/tmp/dzawrt-firstboot.lock}" \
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
      echo "== Installer wwand DzaWrt gagal rc=$rc $(date); penanda .installed tidak ditulis, dicoba lagi boot berikutnya ==" >> "$log" 2>/dev/null
    fi
    exit "$rc"
  ) </dev/null >/dev/null 2>&1 &
  return 0
}
