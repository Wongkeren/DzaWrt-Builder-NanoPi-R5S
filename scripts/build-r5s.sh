#!/usr/bin/env bash
# Builder NanoPi R5S DzaWrt: ImageBuilder resmi OpenWrt / ImmortalWrt.
# Pemakaian: bash scripts/build-r5s.sh [--dry-run] <sumber-versi> [ukuran-rootfs-MiB] [wwand|modemmanager] [pilihan=nilai ...]
#   official-25.12.6 | official-24.10.8
#   immortal-25.12.2 | immortal-24.10.7
# Pilihan aplikasi sama builder STB (env atau argumen kunci=nilai):
#   NIKKI OPENCLASH TOMATO ADGUARD JARVISWRT OPTIMASI_STARLINK CONTROL_MANAGER (bawaan false)
#   PANEL_DZAWRT (bawaan true); modemdata tertanam pada cabang 25 (dilewati di 24, tidak ada .ipk).
# Nilai: true/false/on/off/1/0. --dry-run: cetak rencana pilihan +
# package ImageBuilder, tanpa jaringan, tanpa build.
set -euo pipefail
umask 022
cd "$(dirname "$0")/.."
DRY_RUN=0
POS=()
for a in "$@"; do
  case "$a" in
    --dry-run) DRY_RUN=1 ;;
    profil=*|nikki=*|openclash=*|tomato=*|adguard=*|jarviswrt=*|panel_dzawrt=*|optimasi_starlink=*|control_manager=*)
      k="${a%%=*}"; v="${a#*=}"
      case "$k" in
        profil) PROFIL="$v" ;;
        nikki) NIKKI="$v" ;; openclash) OPENCLASH="$v" ;;
        tomato) TOMATO="$v" ;; adguard) ADGUARD="$v" ;;
        jarviswrt) JARVISWRT="$v" ;;
        panel_dzawrt) PANEL_DZAWRT="$v" ;;
        optimasi_starlink) OPTIMASI_STARLINK="$v" ;;
        control_manager) CONTROL_MANAGER="$v" ;;
      esac ;;
    *=*) echo "Pilihan tidak dikenal: $a"; exit 1 ;;
    *) POS+=("$a") ;;
  esac
done
PILIH="${POS[0]:-official-25.12.6}"
ROOTFS_MIB="${POS[1]:-1024}"
MODEM="${POS[2]:-wwand}"
bool() { # nama nilai -> on/off, gagal bila tidak dikenal
  case "$(printf '%s' "$2" | tr '[:upper:]' '[:lower:]')" in
    true|on|1|yes|ya) echo on ;;
    false|off|0|no|tidak|'') echo off ;;
    *) echo "Nilai pilihan $1 tidak dikenal: $2 (pakai true/false)" >&2; exit 1 ;;
  esac
}
NIKKI="$(bool nikki "${NIKKI:-false}")"
OPENCLASH="$(bool openclash "${OPENCLASH:-false}")"
TOMATO="$(bool tomato "${TOMATO:-false}")"
ADGUARD="$(bool adguard "${ADGUARD:-false}")"
JARVISWRT="$(bool jarviswrt "${JARVISWRT:-false}")"
PANEL_DZAWRT="$(bool panel_dzawrt "${PANEL_DZAWRT:-true}")"
OPTIMASI_STARLINK="$(bool optimasi_starlink "${OPTIMASI_STARLINK:-false}")"
CONTROL_MANAGER="$(bool control_manager "${CONTROL_MANAGER:-false}")"
PROFIL="$(printf '%s' "${PROFIL:-umum}" | tr '[:upper:]' '[:lower:]')"
case "$PROFIL" in umum|starlink) ;; *) echo "Profil tidak dikenal: $PROFIL (pilih umum/starlink)"; exit 1;; esac
if [ "$PROFIL" = starlink ]; then
  # Khusus Starlink ringan: isi tetap, modem tidak semua masuk.
  NIKKI=off; OPENCLASH=off; TOMATO=off; CONTROL_MANAGER=off
  ADGUARD=on; JARVISWRT=on; PANEL_DZAWRT=on; OPTIMASI_STARLINK=on
  # Pilihan manajer modem diabaikan total (skip): nilai apa pun, termasuk
  # wwand di cabang 24, tidak dipakai dan tidak menggagalkan build.
  MODEM=tanpa-modem
else
  case "$MODEM" in wwand|modemmanager) ;; *) echo "Manajer modem tidak dikenal: $MODEM"; exit 1;; esac
fi
case "$PILIH" in
  official-25.12.6) SUMBER=official; VERSI=25.12.6; PREFIX=openwrt;    BASE=https://downloads.openwrt.org/releases;    PKGVER=25.12.6 ;;
  official-24.10.8) SUMBER=official; VERSI=24.10.8; PREFIX=openwrt;    BASE=https://downloads.openwrt.org/releases;    PKGVER=24.10.8 ;;
  immortal-25.12.2) SUMBER=immortal; VERSI=25.12.2; PREFIX=immortalwrt; BASE=https://downloads.immortalwrt.org/releases; PKGVER=25.12.6 ;;
  immortal-24.10.7) SUMBER=immortal; VERSI=24.10.7; PREFIX=immortalwrt; BASE=https://downloads.immortalwrt.org/releases; PKGVER=24.10.8 ;;
  *) echo "Pilihan tidak dikenal: $PILIH"; exit 1 ;;
esac
# Nikki/OpenClash ada .ipk 24, .apk 25; wwand+modemdata hanya .apk 25.
case "$PKGVER" in
  25.*) ;;
  *)
    if [ "$PROFIL" = umum ] && [ "$MODEM" = wwand ]; then
      echo "PERINGATAN: wwand hanya cabang 25; $PILIH otomatis pakai modemmanager." >&2
      MODEM=modemmanager
    fi
    [ "$PROFIL" = umum ] && echo "PERINGATAN: modemdata hanya .apk cabang 25, dilewati untuk $PILIH." >&2 ;;
esac
PILIHAN="profil=$PROFIL,nikki=$NIKKI,openclash=$OPENCLASH,tomato=$TOMATO,adguard=$ADGUARD,jarviswrt=$JARVISWRT,panel_dzawrt=$PANEL_DZAWRT,optimasi_starlink=$OPTIMASI_STARLINK,control_manager=$CONTROL_MANAGER,$([ "$PROFIL" = starlink ] && echo modemdata=off || echo modemdata=selalu-25)"
daftar() { # pasangan nama=nilai... -> nama yang on, koma; '-' bila kosong
  local out="" p
  for p in "$@"; do [ "${p#*=}" = on ] && out="${out:+$out,}${p%%=*}"; done
  echo "${out:--}"
}
APPS="$(daftar "nikki=$NIKKI" "openclash=$OPENCLASH" "tomato=$TOMATO" "adguard=$ADGUARD")"
PKGS="$(daftar "panel_dzawrt=$PANEL_DZAWRT" "jarviswrt=$JARVISWRT" "optimasi_starlink=$OPTIMASI_STARLINK" "control_manager=$CONTROL_MANAGER")"
# Dependensi ImageBuilder per aplikasi, sama daftar builder STB.
DEPS=""; [ "$PROFIL" = umum ] && DEPS="sms-tool" # modemdata profil umum
[ "$NIKKI" = on ] && DEPS="$DEPS ip-full kmod-dummy kmod-inet-diag kmod-nft-socket kmod-nft-tproxy kmod-tun yq"
[ "$OPENCLASH" = on ] && DEPS="$DEPS bash ip-full kmod-tun kmod-nft-tproxy kmod-inet-diag luci-compat ruby ruby-yaml unzip"
[ "$TOMATO" = on ] && DEPS="$DEPS kmod-tun ip-full"
[ "$ADGUARD" = on ] && DEPS="$DEPS adguardhome luci-app-adguardhome"
[ "$OPTIMASI_STARLINK" = on ] && DEPS="$DEPS sqm-scripts kmod-sched-cake"
[ "$JARVISWRT" = on ] && DEPS="$DEPS tailscale"
# control-manager DEPENDS (Makefile Builder Package): dnsmasq-full
# nftables https-dns-proxy curl ca-bundle jsonfilter
# coreutils-timeout; semuanya sudah ada di base di bawah, dedup
# PACKAGES membuang duplikatnya, baris ini menjaga bila base berubah.
[ "$CONTROL_MANAGER" = on ] && DEPS="$DEPS dnsmasq-full nftables https-dns-proxy curl ca-bundle jsonfilter coreutils-timeout"
# panel_dzawrt: coreutils-base64 coreutils-timeout; jarviswrt: jsonfilter ip-full (sudah dasar).
MODEMPKG=""; [ "$PROFIL" = umum ] && MODEMPKG="$(bash scripts/modem-packages.sh "$MODEM")"
RAW="$MODEMPKG luci luci-theme-material php8 php8-cgi php8-fastcgi php8-fpm php8-mod-session php8-mod-ctype php8-mod-fileinfo php8-mod-zip php8-mod-iconv php8-mod-mbstring kmod-rtl8xxxu rtl8188fu-firmware wpad-mbedtls iw wifi-scripts wireless-regdb dnsmasq-full -dnsmasq https-dns-proxy nftables iptables-nft ip-full -ip-tiny -ip-bridge ca-bundle curl jsonfilter flock coreutils-base64 coreutils-timeout conntrack $DEPS"
PACKAGES=""; declare -A SUDAH=()
for p in $RAW; do
  [ -n "${SUDAH[$p]:-}" ] && continue
  SUDAH[$p]=1; PACKAGES="${PACKAGES:+$PACKAGES }$p"
done
echo "== Profil: $PROFIL, sumber: $SUMBER $VERSI, rootfs ${ROOTFS_MIB} MiB, manajer modem: $([ "$PROFIL" = starlink ] && echo tanpa-modem || echo "$MODEM") (package DzaWrt format $PKGVER) =="
echo "== Pilihan aplikasi: $PILIHAN =="
if [ "$DRY_RUN" = 1 ]; then
  echo "PACKAGES ImageBuilder: $PACKAGES"
  python3 scripts/inject-apps.py --dry-run $([ "$PROFIL" = starlink ] && echo --tanpa-modemdata) "$PKGVER" /tmp/dzawrt-overlay-dry "$APPS"
  python3 scripts/inject-packages.py --dry-run "$PKGVER" /tmp/dzawrt-overlay-dry "$PKGS"
  bash scripts/make-notes.sh "$SUMBER" "$VERSI" "$PKGVER" "$ROOTFS_MIB" "$MODEM" "$PILIHAN" >/dev/null
  echo "Dry-run selesai: tanpa jaringan, tidak ada build."
  exit 0
fi
URL="$BASE/$VERSI/targets/rockchip/armv8"
IB="$PREFIX-imagebuilder-$VERSI-rockchip-armv8.Linux-x86_64.tar.zst"
mkdir -p .work; WORK="$(mktemp -d "$PWD/.work/build.XXXXXX")"; trap 'rm -rf "$WORK"' EXIT
curl -fsSL -A 'DzaWrt-Builder/1.0' "$URL/sha256sums" -o "$WORK/sha256sums"
grep -F " *$IB" "$WORK/sha256sums" > "$WORK/ib.sha256" || { echo "ImageBuilder $IB tidak ada di $URL"; exit 1; }
curl -fL --retry 5 -A 'DzaWrt-Builder/1.0' "$URL/$IB" -o "$WORK/$IB"
(cd "$WORK" && sha256sum -c ib.sha256)
tar --no-same-owner --zstd -xf "$WORK/$IB" -C "$WORK"
IBDIR="$(find "$WORK" -maxdepth 1 -type d -name '*imagebuilder*' | head -1)"
[ -n "$IBDIR" ] || { echo "Folder ImageBuilder tidak ditemukan"; exit 1; }
# Overlay: uci-defaults DzaWrt + aplikasi/package terpilih tertanam.
OVERLAY="$WORK/files"; cp -r files "$OVERLAY"; chmod +x "$OVERLAY/etc/uci-defaults/"*
python3 scripts/inject-packages.py "$PKGVER" "$OVERLAY" "$PKGS"
python3 scripts/inject-apps.py $([ "$PROFIL" = starlink ] && echo --tanpa-modemdata) "$PKGVER" "$OVERLAY" "$APPS"
python3 scripts/inject-tinyfm.py "$OVERLAY"
if [ "$PROFIL" = umum ] && [ "$MODEM" = wwand ]; then
  cp scripts/wwand-firstboot.sh "$OVERLAY/etc/uci-defaults/98-dzawrt-wwand"; chmod +x "$OVERLAY/etc/uci-defaults/98-dzawrt-wwand"
  # Di repo wwand berupa teks base64 (*.apk.b64); decode ke overlay.
  for f in "$OVERLAY"/root/wwand-packages/*.apk.b64; do base64 -d "$f" > "${f%.b64}"; rm "$f"; done
  ls "$OVERLAY"/root/wwand-packages/*.apk >/dev/null
else rm -rf "$OVERLAY/root/wwand-packages"; fi
echo "== Rakit image friendlyarm_nanopi-r5s, rootfs ${ROOTFS_MIB} MiB =="
echo "PACKAGES ImageBuilder: $PACKAGES"
make -C "$IBDIR" image PROFILE=friendlyarm_nanopi-r5s \
  PACKAGES="$PACKAGES" FILES="$OVERLAY" ROOTFS_PARTSIZE="$ROOTFS_MIB"
rm -rf dist; mkdir -p dist
find "$IBDIR/bin" -name '*friendlyarm_nanopi-r5s*sysupgrade.img.gz' -exec cp -v {} dist/ \;
[ "$(find dist -name '*.img.gz' | wc -l)" -gt 0 ] || { echo "Image tidak terbentuk"; exit 1; }
# Nama file download dibedakan per sumber+versi agar Official dan
# ImmortalWrt tidak sama namanya sesudah diunduh; jenis filesystem
# (ext4/squashfs) dari nama asli dipertahankan.
for f in dist/*.img.gz; do
  base="$(basename "$f")"; jenis=""
  case "$base" in *ext4*) jenis="-ext4";; *squashfs*) jenis="-squashfs";; esac
  baru="dzawrt-nanopi-r5s-${PROFIL}-${SUMBER}-${VERSI}${jenis}-sysupgrade.img.gz"
  [ "$base" = "$baru" ] || mv -v "$f" "dist/$baru"
done
# Image sysupgrade punya metadata ekor sesudah gzip; cek magic saja.
for f in dist/*.img.gz; do [ "$(head -c2 "$f" | od -An -tx1 | tr -d ' \n')" = 1f8b ] || { echo "Bukan gzip: $f"; exit 1; }; done
(cd dist && sha256sum *.img.gz > SHA256SUMS.txt)
bash scripts/make-notes.sh "$SUMBER" "$VERSI" "$PKGVER" "$ROOTFS_MIB" "$MODEM" "$PILIHAN" > dist/notes.md
ls -lh dist
