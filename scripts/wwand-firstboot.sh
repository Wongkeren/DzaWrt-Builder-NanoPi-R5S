#!/bin/sh
# Pasang wwand tertanam offline saat boot pertama (cabang 25, .apk).
# Jalan di latar belakang sesudah LuCI lewat init S99. Gagal -> exit
# bukan 0 dan penanda .installed tidak ditulis oleh init, jadi
# pemasangan dicoba lagi boot berikutnya tanpa menahan boot ini.
WWAND_DIR="${DZAWRT_WWAND_DIR:-/root/wwand-packages}"
LOG="${DZAWRT_WWAND_LOG:-/root/wwand-install.log}"
INIT_DIR="${DZAWRT_INIT_DIR:-/etc/init.d}"
rc=0
{
echo "== Pasang wwand DzaWrt $(date) =="
if ls "$WWAND_DIR"/*.apk >/dev/null 2>&1; then
  if command -v apk >/dev/null 2>&1; then
    timeout 600 apk add --allow-untrusted --force-non-repository "$WWAND_DIR"/*.apk </dev/null
    st=$?
  else
    echo "GAGAL: ada berkas .apk wwand tetapi perintah apk tidak ditemukan"
    st=1
  fi
  echo "apk wwand rc=$st"
  [ "$st" = 0 ] || rc=1
  if [ "$rc" = 0 ]; then
    if [ -x "$INIT_DIR/wwand" ]; then
      timeout 30 "$INIT_DIR/wwand" enable </dev/null
      st=$?
      echo "enable wwand rc=$st"
      [ "$st" = 0 ] || rc=1
      if [ "$rc" = 0 ]; then
        timeout 30 "$INIT_DIR/wwand" start </dev/null
        st=$?
        echo "start wwand rc=$st"
        [ "$st" = 0 ] || rc=1
      fi
    else
      echo "GAGAL: service wwand tidak ditemukan sesudah pemasangan"
      rc=1
    fi
  fi
else
  echo "GAGAL: tidak ada berkas .apk wwand tertanam di $WWAND_DIR"
  rc=1
fi
echo "== Selesai rc=$rc =="
} >> "$LOG" 2>&1
exit "$rc"
