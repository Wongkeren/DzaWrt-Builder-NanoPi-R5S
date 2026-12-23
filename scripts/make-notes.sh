#!/usr/bin/env bash
# Catatan release NanoPi R5S sesuai pilihan workflow.
# Arg: sumber versi pkgver rootfs_mib manajer_modem pilihan
set -euo pipefail
SUMBER="$1"; VERSI="$2"; PKGVER="$3"; MIB="$4"; MODEM="${5:-wwand}"
PILIHAN="${6:-nikki=off,openclash=off,tomato=off,adguard=off,jarviswrt=off,panel_dzawrt=on,optimasi_starlink=off,modemdata=selalu}"
if [ "$MODEM" = wwand ]; then MODEMNAMA="wwand (tertanam offline, cabang 25, auto-fix USB path dan usb-mode cleaner aktif sendiri pada profil umum)"; elif [ "$MODEM" = modemmanager ]; then MODEMNAMA="ModemManager (auto-fix deteksi QMI/MBIM/NCM dan usb-mode cleaner aktif sendiri pada profil umum; PPP hanya cadangan terakhir)"; else MODEMNAMA="tanpa modem (profil starlink ringan)"; fi
if [ "$SUMBER" = official ]; then NAMA="OpenWrt Official"; else NAMA="ImmortalWrt"; fi
nilai() { printf '%s' "$PILIHAN" | tr ',' '\n' | sed -n "s/^$1=//p" | head -1; }
TERPILIH=""; TIDAK=""
tambah() { # nama-tampil kunci
  if [ "$(nilai "$2")" = on ]; then TERPILIH="${TERPILIH:+$TERPILIH, }$1";
  else TIDAK="${TIDAK:+$TIDAK, }$1"; fi
}
tambah "Nikki" nikki
tambah "OpenClash" openclash
tambah "Tomato Tunnel + tambahan xray" tomato
tambah "AdGuard Home" adguard
tambah "JarvisWrt (saklar Remote bawaan OFF)" jarviswrt
tambah "Panel DzaWrt" panel_dzawrt
tambah "Optimasi Starlink" optimasi_starlink
tambah "Tiny File Manager + PHP" tinyfilemanager
tambah "Alat tambahan (htop/nano/parted/e2fsprogs/fdisk/lsblk/resize2fs/dosfstools)" alat_tambahan
PROFIL="$(nilai profil)"; [ -n "$PROFIL" ] || PROFIL=umum
[ -n "$TERPILIH" ] || TERPILIH="(tidak ada aplikasi pilihan)"
[ -n "$TIDAK" ] || TIDAK="(tidak ada)"
if [ "$(nilai tinyfilemanager)" = on ]; then
  TINYFM_TEKS="- Tiny File Manager tertanam (menu NAS > Tiny File Manager). Auth Tiny File Manager mati bawaan (use_auth=0) sejak boot pertama, tanpa login admin/admin terpisah; menu LuCI tetap di balik login LuCI, tetapi akses langsung /tinyfilemanager/ dari LAN ikut terbuka tanpa login, jadi jangan buka port web router ke WAN. Daftar file root langsung tampil habis flash (root_path langsung '/.', scandir tanpa gerbang is_readable, stat baris file cast aman, cache translasi, php.ini memory_limit 16M + session.save_path /tmp + log error PHP /tmp/php-error.log)."
else
  TINYFM_TEKS="- Tiny File Manager tidak dipilih: PHP dan file TinyFM tidak masuk rootfs build ini."
fi
cat <<EOF
## Download

[Download image NanoPi R5S $PROFIL $NAMA $VERSI di Release ini](https://github.com/Wongkeren/DzaWrt-Builder-NanoPi-R5S/releases/tag/nanopi-r5s-$PROFIL-$SUMBER-$VERSI)

# NanoPi R5S Terbaru — $NAMA $VERSI

Dibuat oleh DzaWrt — builder dan developer OpenWrt mandiri.

## Hasil build (isi terpilih)
- Image sysupgrade NanoPi R5S (RK3568, target rockchip/armv8, profil friendlyarm_nanopi-r5s) dari ImageBuilder $NAMA $VERSI, partisi rootfs $MIB MiB.
- Sumber/versi terpilih: $SUMBER-$VERSI (package DzaWrt format $PKGVER). Partisi rootfs terpilih: $MIB MiB.
- Profil build: **$PROFIL**. Nama file image: \`dzawrt-nanopi-r5s-${PROFIL}-${SUMBER}-${VERSI}...-sysupgrade.img.gz\` (dibedakan per profil+sumber+versi agar unduhan tidak sama namanya).
- Tiap run menerbitkan Release baru bertag unik per profil+sumber+versi (nanopi-r5s-$PROFIL-$SUMBER-$VERSI-tanggal-run); Release lama tetap tersimpan di GitHub; builder tidak pernah menghapus atau menimpa hasil apa pun, penghapusan hanya manual oleh pemilik repo.
- Aplikasi terpilih: $TERPILIH. $([ "$PROFIL" = starlink ] && echo "Profil Starlink: aplikasi mengikuti centang persis, yang tidak dicentang tidak masuk image; package/manajer modem dan modemdata tidak masuk, tethering HP USB RNDIS/CDC-Ether tetap masuk." || echo "modemdata tertanam pada cabang 25 (dilewati di 24, tidak ada .ipk), terpasang offline saat boot pertama.")
- Aplikasi tidak dipilih (tidak tertanam): $TIDAK.
- Pilihan mentah workflow: \`$PILIHAN\`, manajer_modem=$MODEM.
- $([ "$PROFIL" = starlink ] && echo "Tanpa manajer modem, tethering HP USB RNDIS/CDC-Ether tertanam: dish Starlink colok LAN ke port WAN R5S, WAN DHCP bawaan." || echo "Manajer modem terpilih: $MODEMNAMA saja, tidak dua-duanya. Package modem dasar USB QMI/MBIM/NCM/Huawei-NCM/CDC-Ether/RNDIS/subset/EEM/Sierra/HSO, serial/ACM, uqmi/umbim, luci-proto-qmi/mbim/ncm, MHI PCIe tertanam. Adapter mandiri LAN-to-LAN: colok LAN modem ke port WAN R5S, WAN DHCP bawaan; tethering HP USB DHCP metric 20. Belum teruji di semua modem/adapter asli.")
- Aplikasi/package terpilih tertanam di /root/dzawrt-apps dan /root/dzawrt-packages, terpasang sendiri offline saat boot pertama (unduhan upstream terpaku SHA256; package DzaWrt terpilih wajib tertanam dari Release Builder Package; gagal unduh menggagalkan build, image tanpa package terpilih tidak diterbitkan). Optimasi Starlink bila terpilih: backend rpcd executable dan objek ubus terdaftar sesudah rpcd reload (tanpa RPCError Object not found). AdGuard Home bila terpilih: inti package ImageBuilder adguardhome; LuCI cabang 25 luci-app-adguardhome resmi, cabang 24 LuCI AdGuard Home 24 buatan DzaWrt 1.0.2-r1 tertanam vendor dan terpasang offline saat boot pertama (feed resmi 24 tidak menyediakan LuCI-nya).
- Terminal web ttyd + luci-app-ttyd tertanam di profil umum dan starlink, cabang 24 dan 25: menu LuCI Services > Terminal, hanya dari LAN, login root wajib password.
- Attended Sysupgrade luci-app-attendedsysupgrade tertanam di profil umum dan starlink, cabang 24 dan 25: menu LuCI System > Attended Sysupgrade. Peringatan: menu itu memakai ASU resmi upstream, upgrade lewat menu tersebut menghasilkan image resmi dan package DzaWrt custom bisa hilang; menu itu pilihan pengguna, bukan jalur upgrade DzaWrt utama. Jalur upgrade DzaWrt utama tetap image Release builder ini.
- Package aplikasi/utilitas disamakan dengan builder STB HG680P (paritas): tethering iPhone, tar/wget-ssl/picocom, bash/yq, ppp/pppoe, zoneinfo-asia dan aplikasi pilihan yang sama tertanam di semua profil dan cabang; yang berbeda hanya package sistem/perangkat rockchip. Tiny File Manager + PHP dan alat tambahan (htop/nano/parted/e2fsprogs/fdisk/lsblk/resize2fs/dosfstools) adalah pilihan centang: tidak dicentang berarti tidak masuk rootfs, image lebih ringan. https-dns-proxy tidak disertakan.
- Login LuCI pertama: http://192.168.1.1 — user \`root\`, password \`root\`. WAJIB ganti password root segera setelah login pertama.

## Update / isi
- Pilihan profil: umum seperti biasa, atau starlink (tanpa manajer modem/modemdata, tethering HP USB tetap; aplikasi mengikuti centang persis). Profil umum: sumber/versi, manajer modem, rootfs, centang aplikasi; modemdata cabang 25.
- Sumber bisa dipilih saat Run workflow: OpenWrt Official (25.12.7 / 24.10.8) atau ImmortalWrt (25.12.2 / 24.10.7). Jangan campur upgrade antar sumber dengan simpan pengaturan; pindah sumber = pasang bersih.
- Versi persis build ini: $NAMA $VERSI. Untuk Official, patch terbaru terdeteksi otomatis saat Run dari rilis resmi OpenWrt (sama seperti firmware-selector.openwrt.org): dropdown workflow statis menyebut patch persis terbaru saat file workflow ditulis (official-25.12.7), tetapi bila patch lebih baru sudah rilis (mis. 25.12.8) build otomatis memakainya dan nama file image, tag/judul Release, serta catatan ini menyebut versi persis hasil deteksi itu. Minimum tidak pernah di bawah 25.12.7 / 24.10.8; deteksi gagal membuat build berhenti jelas, tidak diam-diam memakai versi lama.
- Nikki/OpenClash/Tomato tersedia 24/25 (.ipk upstream cabang 24, .apk cabang 25; Nikki v1.27.0). modemdata dan wwand hanya cabang 25; di 24 modemdata dilewati dan manajer modem ModemManager.
- Nama kernel: versi pada uname -r adalah versi kernel upstream sebenarnya dan terikat ke folder modul serta vermagic, jadi tidak diganti menjadi -dzawrt agar modul modem dan sysupgrade tetap aman. Branding DzaWrt tampil pada nama file image, hostname Dza-Wrt, banner, panel, dan catatan Release ini.
- Hostname Dza-Wrt, zona Asia/Jakarta, NTP Indonesia, banner DzaWrt, modeswitch Huawei ME909s/DW5821E dihapus, tema Material, tethering HP usb0/eth1 metric 20 zona wan (eth1 hanya bila belum dipakai port bawaan), login root/root wajib diganti.

## Syarat dan langkah pasang (langkah demi langkah)
1. Syarat: NanoPi R5S asli, microSD bagus, kabel LAN, catu daya stabil. Backup pengaturan lama dulu.
2. Verifikasi SHA256 image terhadap SHA256SUMS.txt.
3. Tulis image .img.gz ke microSD (balenaEtcher/Rufus), pasang microSD, nyalakan, uji boot dari microSD dulu.
4. Sambung kabel ke port LAN, buka http://192.168.1.1, login root/root, langsung ganti password (WAJIB ganti).
5. Cek port WAN/LAN sesuai label, internet, dan menu aplikasi terpilih di atas. Log pasang: /root/dzawrt-apps/install.log dan /root/dzawrt-packages/install.log.
6. JarvisWrt bila terpilih: lokal tanpa Tailscale; package Tailscale terpasang otomatis di R5S, jalankan tailscale up dan login akun sama di HP/PC, jangan buka port publik. Saklar Remote bawaan OFF.
7. Optimasi Starlink bila terpilih: backend rpcd executable dan objek ubus terdaftar sesudah rpcd reload (tanpa RPCError Object not found). AdGuard Home bila terpilih: selesaikan wizard-nya, DNS port 5353 dan web UI port 3000. Sebelum wizard selesai DNS tetap normal lewat upstream WAN; dnsmasq (port 53) baru diarahkan otomatis ke AdGuard 127.0.0.1#5353 sesudah wizard selesai dan listener AdGuard menjawab, dan redirect dilepas bersih otomatis bila AdGuard mati.
8. eMMC hanya sesudah microSD terbukti stabil; gagal boot cabut microSD untuk kembali.

## Kelemahan / belum teruji
- Belum terbukti boot di hardware R5S asli; build hijau bukan bukti boot.
- Package ImmortalWrt memakai format cabang yang sama dari Builder Package ($PKGVER), bukan build khusus ImmortalWrt; dependensi bisa beda.
- wwand hanya cabang 25 (.apk); cabang 24 pakai ModemManager. Modem belum teruji di hardware R5S asli.
- Nikki dan OpenClash jangan diaktifkan bersamaan (sama-sama transparent proxy, rebut DNS/TUN/route); aktifkan satu saja. Tomato autostart bawaan mati.
- WiFi internal tidak ada di R5S; perlu AP terpisah atau dongle USB RTL8188FU (driver rtl8xxxu + firmware + wpad tertanam, belum teruji hardware R5S).
$TINYFM_TEKS
- Package DzaWrt, aplikasi, dan wwand boot pertama dipasang satu-satu di latar belakang sesudah network dan LuCI naik (init S99, bukan tahap boot awal) dengan lock berbatas waktu dan timeout keras; pemasangan yang menggantung tidak menahan boot/LAN/LuCI, gagal pasang tidak ditandai selesai dan dicoba lagi boot berikutnya, log di /root/dzawrt-packages/install.log, /root/dzawrt-apps/install.log, dan /root/wwand-install.log.
- Rootfs besar perlu perluasan partisi sesudah pasang eMMC bila mau memakai seluruh eMMC.
- Password bawaan root/root hanya login pertama; WAJIB ganti segera.
EOF
