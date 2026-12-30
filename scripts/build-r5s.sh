#!/usr/bin/env bash
# Builder NanoPi R5S DzaWrt (ImageBuilder OpenWrt/ImmortalWrt).
# Pemakaian: bash scripts/build-r5s.sh [--dry-run] <sumber-versi> [rootfs-MiB] [wwand|modemmanager] [pilihan=nilai ...]
# Pilihan: NIKKI OPENCLASH TOMATO ADGUARD JARVISWRT OPTIMASI_STARLINK (false),
# PANEL_DZAWRT TINYFILEMANAGER ALAT_TAMBAHAN (true). Tidak dicentang = tidak masuk.
set -euo pipefail
umask 022
cd "$(dirname "$0")/.."
DRY_RUN=0
POS=()
for a in "$@"; do
  case "$a" in
    --dry-run) DRY_RUN=1 ;;
    profil=*|dzatunnel=*|nikki=*|openclash=*|tomato=*|adguard=*|jarviswrt=*|tailscale=*|panel_dzawrt=*|optimasi_starlink=*|tinyfilemanager=*|alat_tambahan=*)
      k="${a%%=*}"; v="${a#*=}"
      case "$k" in
        profil) PROFIL="$v" ;;
        dzatunnel) DZATUNNEL="$v" ;; nikki) NIKKI="$v" ;; openclash) OPENCLASH="$v" ;;
        tomato) TOMATO="$v" ;; adguard) ADGUARD="$v" ;;
        jarviswrt) JARVISWRT="$v" ;;
        tailscale) TAILSCALE="$v" ;;
        panel_dzawrt) PANEL_DZAWRT="$v" ;;
        optimasi_starlink) OPTIMASI_STARLINK="$v" ;;
        tinyfilemanager) TINYFILEMANAGER="$v" ;;
        alat_tambahan) ALAT_TAMBAHAN="$v" ;;
      esac ;;
    *=*) echo "Pilihan tidak dikenal: $a"; exit 1 ;;
    *) POS+=("$a") ;;
  esac
done
PILIH="${POS[0]:-official-25.12.7}"
ROOTFS_MIB="${POS[1]:-1024}"
MODEM="${POS[2]:-wwand}"
bool() { # nama nilai -> on/off, gagal bila tidak dikenal
  case "$(printf '%s' "$2" | tr '[:upper:]' '[:lower:]')" in
    true|on|1|yes|ya) echo on ;;
    false|off|0|no|tidak|'') echo off ;;
    *) echo "Nilai pilihan $1 tidak dikenal: $2 (pakai true/false)" >&2; exit 1 ;;
  esac
}
DZATUNNEL="$(bool dzatunnel "${DZATUNNEL:-false}")"
NIKKI="$(bool nikki "${NIKKI:-false}")"
OPENCLASH="$(bool openclash "${OPENCLASH:-false}")"
TOMATO="$(bool tomato "${TOMATO:-false}")"
ADGUARD="$(bool adguard "${ADGUARD:-false}")"
JARVISWRT="$(bool jarviswrt "${JARVISWRT:-false}")"
TAILSCALE="$(bool tailscale "${TAILSCALE:-false}")"
PANEL_DZAWRT="$(bool panel_dzawrt "${PANEL_DZAWRT:-true}")"
OPTIMASI_STARLINK="$(bool optimasi_starlink "${OPTIMASI_STARLINK:-false}")"
TINYFILEMANAGER="$(bool tinyfilemanager "${TINYFILEMANAGER:-true}")"
ALAT_TAMBAHAN="$(bool alat_tambahan "${ALAT_TAMBAHAN:-true}")"
PROFIL="$(printf '%s' "${PROFIL:-umum}" | tr '[:upper:]' '[:lower:]')"
case "$PROFIL" in umum|starlink) ;; *) echo "Profil tidak dikenal: $PROFIL (pilih umum/starlink)"; exit 1;; esac
if [ "$PROFIL" = starlink ]; then
  # Profil starlink hanya berarti tanpa manajer modem/modemdata.
  # Semua aplikasi mengikuti centang persis: tidak dicentang berarti
  # package-nya benar-benar tidak masuk image, dicentang berarti masuk.
  # Manajer modem diabaikan total, tidak menggagalkan build.
  MODEM=tanpa-modem
else
  case "$MODEM" in wwand|modemmanager) ;; *) echo "Manajer modem tidak dikenal: $MODEM"; exit 1;; esac
fi
# Dropdown workflow statis menyebut patch persis terbaru saat ini
# (official-25.12.7 / official-24.10.8). Nilai itu minimum, bukan
# terpaku: saat Run resolver mendeteksi patch stabil terbaru resmi
# OpenWrt (sama seperti firmware-selector.openwrt.org) yang
# ImageBuilder-nya benar tersedia, mis. 25.12.8 bila sudah rilis.
# Deteksi gagal = berhenti jelas, tidak diam-diam memakai versi lama.
# Cabang polos (official-25.12) tetap diterima, minimum sama.
# Dry-run tanpa jaringan menampilkan minimum; dry-run dengan
# DZAWRT_VERSION_LISTING_FILE mensimulasikan deteksi dari listing itu.
resolve_ver() { # cabang minimum
  if [ "$DRY_RUN" = 1 ] && [ -z "${DZAWRT_VERSION_LISTING_FILE:-}" ]; then echo "$2";
  else python3 scripts/resolve-openwrt-version.py "$1" "$2" imagebuilder rockchip-armv8; fi
}
# ImmortalWrt juga auto-update: patch terbaru cabangnya dari listing
# resmi ImmortalWrt, dropdown hanya minimum (25.12.2 / 24.10.7).
resolve_ver_immortal() { # cabang minimum
  if [ "$DRY_RUN" = 1 ] && [ -z "${DZAWRT_VERSION_LISTING_FILE:-}" ]; then echo "$2";
  else DZAWRT_VERSION_SOURCES="https://downloads.immortalwrt.org/releases/" \
       DZAWRT_VERSION_BASE="https://downloads.immortalwrt.org/releases" \
       DZAWRT_VERSION_PREFIX="immortalwrt" \
       python3 scripts/resolve-openwrt-version.py "$1" "$2" imagebuilder rockchip-armv8; fi
}
case "$PILIH" in
  official-25.12|official-25.12.*) SUMBER=official; PREFIX=openwrt; BASE=https://downloads.openwrt.org/releases
    MIN="${PILIH#official-}"; case "$MIN" in 25.12) MIN=25.12.7;; esac
    VERSI="$(resolve_ver 25.12 "$MIN")"; PKGVER="$VERSI" ;;
  official-24.10|official-24.10.*) SUMBER=official; PREFIX=openwrt; BASE=https://downloads.openwrt.org/releases
    MIN="${PILIH#official-}"; case "$MIN" in 24.10) MIN=24.10.8;; esac
    VERSI="$(resolve_ver 24.10 "$MIN")"; PKGVER="$VERSI" ;;
  immortal-25.12|immortal-25.12.*) SUMBER=immortal; PREFIX=immortalwrt; BASE=https://downloads.immortalwrt.org/releases
    MIN="${PILIH#immortal-}"; case "$MIN" in 25.12) MIN=25.12.2;; esac
    VERSI="$(resolve_ver_immortal 25.12 "$MIN")"; PKGVER="$(resolve_ver 25.12 25.12.7)" ;;
  immortal-24.10|immortal-24.10.*) SUMBER=immortal; PREFIX=immortalwrt; BASE=https://downloads.immortalwrt.org/releases
    MIN="${PILIH#immortal-}"; case "$MIN" in 24.10) MIN=24.10.7;; esac
    VERSI="$(resolve_ver_immortal 24.10 "$MIN")"; PKGVER="$(resolve_ver 24.10 24.10.8)" ;;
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
PILIHAN="profil=$PROFIL,dzatunnel=$DZATUNNEL,nikki=$NIKKI,openclash=$OPENCLASH,tomato=$TOMATO,adguard=$ADGUARD,jarviswrt=$JARVISWRT,tailscale=$TAILSCALE,panel_dzawrt=$PANEL_DZAWRT,optimasi_starlink=$OPTIMASI_STARLINK,tinyfilemanager=$TINYFILEMANAGER,alat_tambahan=$ALAT_TAMBAHAN,$([ "$PROFIL" = starlink ] && echo modemdata=off || echo modemdata=selalu-25)"
daftar() { # pasangan nama=nilai... -> nama yang on, koma; '-' bila kosong
  local out="" p
  for p in "$@"; do [ "${p#*=}" = on ] && out="${out:+$out,}${p%%=*}"; done
  echo "${out:--}"
}
APPS="$(daftar "dzatunnel=$DZATUNNEL" "nikki=$NIKKI" "openclash=$OPENCLASH" "tomato=$TOMATO" "adguard=$ADGUARD")"
PKGS="$(daftar "panel_dzawrt=$PANEL_DZAWRT" "jarviswrt=$JARVISWRT" "optimasi_starlink=$OPTIMASI_STARLINK")"
DEPS=""; [ "$PROFIL" = umum ] && DEPS="sms-tool" # modemdata profil umum
# Profil starlink tetap bisa tethering HP USB (RNDIS/CDC-Ether).
[ "$PROFIL" = starlink ] && DEPS="$DEPS kmod-usb-net-rndis kmod-usb-net-cdc-ether"
[ "$DZATUNNEL" = on ] && DEPS="$DEPS ca-bundle curl firewall4 ip-full kmod-dummy kmod-inet-diag kmod-nft-socket kmod-nft-tproxy kmod-tun yq"
[ "$NIKKI" = on ] && DEPS="$DEPS ip-full kmod-dummy kmod-inet-diag kmod-nft-socket kmod-nft-tproxy kmod-tun yq"
[ "$OPENCLASH" = on ] && DEPS="$DEPS bash ip-full kmod-tun kmod-nft-tproxy kmod-inet-diag luci-compat ruby ruby-yaml unzip"
[ "$TOMATO" = on ] && DEPS="$DEPS kmod-tun ip-full"
# LuCI AdGuard resmi hanya ada di feed cabang 25; cabang 24 memakai
# LuCI AdGuard Home 24 buatan DzaWrt 1.0.2-r1 tertanam vendor .ipk.
if [ "$ADGUARD" = on ]; then
  case "$PKGVER" in
    25.*) DEPS="$DEPS adguardhome luci-app-adguardhome" ;;
    *) DEPS="$DEPS adguardhome" ;;
  esac
fi
[ "$OPTIMASI_STARLINK" = on ] && DEPS="$DEPS sqm-scripts kmod-sched-cake"
# Tailscale + LuCI kayak STB: checkbox sendiri, JarvisWrt otomatis
# menyertakan keduanya. LuCI Tailscale Community hanya feed cabang
# 25; cabang 24 hanya package tailscale-nya.
if [ "$TAILSCALE" = on ] || [ "$JARVISWRT" = on ]; then
  DEPS="$DEPS tailscale"
  case "$PKGVER" in
    25.*) DEPS="$DEPS luci-app-tailscale-community" ;;
    *) echo "PERINGATAN: LuCI Tailscale Community tidak ada di cabang 24, hanya tailscale." >&2 ;;
  esac
fi
MODEMPKG=""; [ "$PROFIL" = umum ] && MODEMPKG="$(bash scripts/modem-packages.sh "$MODEM")"
# Package aplikasi/utilitas disamakan dengan builder STB HG680P agar tidak
# ada yang tertinggal di salah satu; yang boleh berbeda hanya package
# sistem/perangkat (kernel, kmod board, bootloader, driver SoC/WiFi).
# https-dns-proxy sengaja tidak disertakan.
RAW="$MODEMPKG luci luci-theme-material ttyd luci-app-ttyd luci-app-attendedsysupgrade kmod-rtl8xxxu rtl8188fu-firmware wpad-mbedtls iw wifi-scripts wireless-regdb dnsmasq-full -dnsmasq nftables iptables-nft ip6tables-nft iptables-mod-filter ip-full -ip-tiny -ip-bridge ca-bundle curl wget-ssl jsonfilter flock bash yq kmod-dummy kmod-inet-diag kmod-nft-socket kmod-nft-tproxy kmod-tun coreutils coreutils-base64 coreutils-mkfifo coreutils-nohup coreutils-sha256sum coreutils-stat coreutils-timeout conntrack blkid block-mount inotifywait kmod-fs-exfat kmod-fs-ext4 kmod-fs-ntfs3 kmod-usb-net-ipheth kmod-usb-storage kmod-usb-storage-uas libimobiledevice libimobiledevice-utils losetup mkf2fs picocom ppp ppp-mod-pppoe tar usb-modeswitch usbmuxd usbutils uuidgen zoneinfo-asia $DEPS"
# Tiny File Manager + PHP dan alat tambahan adalah pilihan centang:
# mati berarti package-nya benar-benar tidak masuk rootfs (image lebih
# ringan, boot lebih enteng). Bawaan tetap on agar fitur tidak hilang diam-diam.
[ "$TINYFILEMANAGER" = on ] && RAW="$RAW php8 php8-cgi php8-fastcgi php8-fpm php8-mod-session php8-mod-ctype php8-mod-fileinfo php8-mod-zip php8-mod-iconv php8-mod-mbstring"
[ "$ALAT_TAMBAHAN" = on ] && RAW="$RAW htop nano parted e2fsprogs fdisk lsblk resize2fs dosfstools"
PACKAGES=""; declare -A SUDAH=()
for p in $RAW; do
  [ -n "${SUDAH[$p]:-}" ] && continue
  SUDAH[$p]=1; PACKAGES="${PACKAGES:+$PACKAGES }$p"
done
echo "== Profil: $PROFIL, sumber: $SUMBER $VERSI, rootfs ${ROOTFS_MIB} MiB, manajer modem: $([ "$PROFIL" = starlink ] && echo tanpa-modem || echo "$MODEM") (package DzaWrt format $PKGVER) =="
AUTOFIX=off; [ "$PROFIL" = umum ] && [ "$MODEM" = wwand ] && AUTOFIX=on
MM_AUTOFIX=off; [ "$PROFIL" = umum ] && [ "$MODEM" = modemmanager ] && MM_AUTOFIX=on
echo "== Pilihan aplikasi: $PILIHAN, wwan_autofix=$AUTOFIX, mm_autofix=$MM_AUTOFIX =="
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
# Cache ImageBuilder antar-run (DZAWRT_IB_CACHE dari workflow): tarball
# tetap diverifikasi SHA256 resmi tiap build, cache rusak = unduh ulang.
IB_CACHE="${DZAWRT_IB_CACHE:-}"
if [ -n "$IB_CACHE" ] && [ -f "$IB_CACHE/$IB" ] && \
   (cd "$IB_CACHE" && sha256sum -c "$WORK/ib.sha256" >/dev/null 2>&1); then
  echo "ImageBuilder dari cache: $IB (SHA256 resmi cocok)"
  cp "$IB_CACHE/$IB" "$WORK/$IB"
else
  curl -fL --retry 5 -A 'DzaWrt-Builder/1.0' "$URL/$IB" -o "$WORK/$IB"
  (cd "$WORK" && sha256sum -c ib.sha256)
  if [ -n "$IB_CACHE" ]; then mkdir -p "$IB_CACHE" && cp "$WORK/$IB" "$IB_CACHE/$IB"; fi
fi
tar --no-same-owner --zstd -xf "$WORK/$IB" -C "$WORK"
IBDIR="$(find "$WORK" -maxdepth 1 -type d -name '*imagebuilder*' | head -1)"
[ -n "$IBDIR" ] || { echo "Folder ImageBuilder tidak ditemukan"; exit 1; }
OVERLAY="$WORK/files"; cp -r files "$OVERLAY"; chmod +x "$OVERLAY/etc/uci-defaults/"*
python3 scripts/inject-packages.py "$PKGVER" "$OVERLAY" "$PKGS"
python3 scripts/inject-apps.py $([ "$PROFIL" = starlink ] && echo --tanpa-modemdata) "$PKGVER" "$OVERLAY" "$APPS"
if [ "$TINYFILEMANAGER" = on ]; then python3 scripts/inject-tinyfm.py "$OVERLAY";
else echo "Tiny File Manager mati: PHP dan file TinyFM tidak ditanam."; fi
if [ "$PROFIL" = umum ] && [ "$MODEM" = wwand ]; then
  # Installer wwand init S99 latar belakang, bukan uci-defaults/S10boot.
  mkdir -p "$OVERLAY/usr/libexec" "$OVERLAY/etc/init.d" "$OVERLAY/etc/rc.d"
  cp scripts/wwand-firstboot.sh "$OVERLAY/usr/libexec/dzawrt-firstboot-wwand"
  cp scripts/wwand-firstboot-init.sh "$OVERLAY/etc/init.d/dzawrt-firstboot-wwand"
  ln -sf ../init.d/dzawrt-firstboot-wwand "$OVERLAY/etc/rc.d/S99dzawrt-firstboot-wwand"
  chmod +x "$OVERLAY/usr/libexec/dzawrt-firstboot-wwand" "$OVERLAY/etc/init.d/dzawrt-firstboot-wwand"
  # Auto-fix wwand panel DzaWrt tertanam dan aktif sendiri saat boot
  # pertama (termasuk bila panel dimatikan); starlink/ModemManager tidak.
  cp -r scripts/wwan-autofix/* "$OVERLAY/"
  cp scripts/wwan-autofix-setup.sh "$OVERLAY/etc/uci-defaults/97-dzawrt-wwan-autofix"
  chmod 755 "$OVERLAY/usr/sbin/dzawrt-wwan-autofix" "$OVERLAY/usr/sbin/dzawrt-wwan-usbmode" \
    "$OVERLAY/usr/sbin/dzawrt-wwan-tool" "$OVERLAY/etc/init.d/dzawrt-wwan-autofix" \
    "$OVERLAY/etc/hotplug.d/usb/99-dzawrt-wwan" "$OVERLAY/etc/uci-defaults/97-dzawrt-wwan-autofix"
  # Di repo wwand berupa teks base64 (*.apk.b64); decode ke overlay.
  for f in "$OVERLAY"/root/wwand-packages/*.apk.b64; do base64 -d "$f" > "${f%.b64}"; rm "$f"; done
  ls "$OVERLAY"/root/wwand-packages/*.apk >/dev/null
else rm -rf "$OVERLAY/root/wwand-packages"; fi
if [ "$PROFIL" = umum ] && [ "$MODEM" = modemmanager ]; then
  # Auto-fix ModemManager tertanam: modem USB adapter terdeteksi dan
  # berjalan lewat port net QMI/MBIM/NCM, bukan jatuh ke PPP (ppp0).
  # Profil starlink ringan tanpa modem tidak memasangnya.
  cp -r scripts/mm-autofix/* "$OVERLAY/"
  cp scripts/mm-autofix-setup.sh "$OVERLAY/etc/uci-defaults/97-dzawrt-mm-autofix"
  chmod 755 "$OVERLAY/usr/sbin/dzawrt-mm-autofix" "$OVERLAY/usr/sbin/dzawrt-mm-usbmode" \
    "$OVERLAY/etc/init.d/dzawrt-mm-autofix" \
    "$OVERLAY/etc/hotplug.d/usb/99-dzawrt-mm" "$OVERLAY/etc/uci-defaults/97-dzawrt-mm-autofix"
fi
echo "== Rakit image friendlyarm_nanopi-r5s, rootfs ${ROOTFS_MIB} MiB =="
echo "PACKAGES ImageBuilder: $PACKAGES"
make -C "$IBDIR" image PROFILE=friendlyarm_nanopi-r5s \
  PACKAGES="$PACKAGES" FILES="$OVERLAY" ROOTFS_PARTSIZE="$ROOTFS_MIB"
rm -rf dist; mkdir -p dist
find "$IBDIR/bin" -name '*friendlyarm_nanopi-r5s*sysupgrade.img.gz' -exec cp -v {} dist/ \;
[ "$(find dist -name '*.img.gz' | wc -l)" -gt 0 ] || { echo "Image tidak terbentuk"; exit 1; }
# Nama dibedakan per sumber+versi; jenis filesystem dipertahankan.
for f in dist/*.img.gz; do
  base="$(basename "$f")"; jenis=""
  case "$base" in *ext4*) jenis="-ext4";; *squashfs*) jenis="-squashfs";; esac
  baru="dzawrt-nanopi-r5s-${PROFIL}-${SUMBER}-${VERSI}${jenis}-sysupgrade.img.gz"
  [ "$base" = "$baru" ] || mv -v "$f" "dist/$baru"
done
# Gerbang verifikasi boot: struktur disk image wajib utuh
# (MBR, idbloader, U-Boot, kernel.img, boot.scr, rootfs).
python3 scripts/verify-boot-r5s.py dist/*.img.gz
# Image sysupgrade punya metadata ekor sesudah gzip; cek magic saja.
for f in dist/*.img.gz; do [ "$(head -c2 "$f" | od -An -tx1 | tr -d ' \n')" = 1f8b ] || { echo "Bukan gzip: $f"; exit 1; }; done
(cd dist && sha256sum *.img.gz > SHA256SUMS.txt)
# Versi kernel persis dari manifest ImageBuilder untuk catatan Release.
KERNEL="$(grep -h '^kernel - ' "$IBDIR"/bin/targets/*/*/*.manifest 2>/dev/null | head -1 | sed 's/^kernel - //; s/~.*//')"
DZAWRT_KERNEL="$KERNEL" bash scripts/make-notes.sh "$SUMBER" "$VERSI" "$PKGVER" "$ROOTFS_MIB" "$MODEM" "$PILIHAN" > dist/notes.md
# Sumber kebenaran versi persis untuk tag/judul Release.
printf '%s-%s\n' "$SUMBER" "$VERSI" > dist/version.txt
echo "Versi persis hasil deteksi otomatis: $SUMBER-$VERSI"
ls -lh dist
