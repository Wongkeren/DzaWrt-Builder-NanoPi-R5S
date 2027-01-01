# Builder NanoPi R5S — DzaWrt

Dibuat oleh **DzaWrt** — builder dan developer OpenWrt mandiri untuk STB Amlogic, board Rockchip, dan jaringan rumahan.

Builder firmware NanoPi R5S cabang 24 dan 25 saja, dengan pilihan workflow yang sama persis dengan builder STB: sumber/versi, manajer modem, ukuran rootfs, dan centang aplikasi. Hasil `.img.gz` + `SHA256SUMS.txt` + catatan release yang mencerminkan isi build terpilih, siap uji microSD lewat GitHub Actions.

## Pilihan workflow (Run workflow)

| Pilihan | Isi | Bawaan |
|---|---|---|
| `sumber` | `official-24.10.8`, `official-25.12.7` (patch terbaru terdeteksi otomatis saat Run; bila 25.12.8 rilis otomatis memakai 25.12.8), `immortal-24.10.7`, `immortal-25.12.2` | `official-25.12.7` |
| `profil` | `umum` seperti biasa; `starlink` tanpa manajer modem/modemdata, tethering HP USB RNDIS/CDC-Ether tetap; aplikasi mengikuti centang persis, tidak dicentang tidak masuk image | `umum` |
| `manajer_modem` | **Hanya profil umum**: `wwand` atau `modemmanager` (pilih satu). **Profil starlink abaikan saja** — pilihan ini tidak dipakai dan tidak menggagalkan build, termasuk wwand di cabang 24 | `wwand` |
| `rootfs_mib` | `512`, `1024`, `2048`, `4096` MiB | `1024` |
| `dzatunnel` | DzaTunnel + mihomo-meta dari feed DzaWrt sendiri (24 .ipk, 25 .apk) | mati |
| `nikki` | Nikki + core mihomo-meta (24 .ipk, 25 .apk) | mati |
| `openclash` | OpenClash + core clash_meta (24 .ipk, 25 .apk) | mati |
| `tomato` | Tomato Tunnel + tambahan xray (24 .ipk, 25 .apk) | mati |
| `adguard` | AdGuard Home (inti `adguardhome` ImageBuilder; LuCI resmi cabang 25, cabang 24 LuCI AdGuard Home 24 buatan DzaWrt 1.0.2-r1 tertanam) | mati |
| `jarviswrt` | JarvisWrt remote (saklar Remote bawaan OFF, otomatis menyertakan Tailscale + LuCI-nya) | mati |
| `tailscale` | Tailscale + LuCI Tailscale Community (LuCI hanya cabang 25) | mati |
| `optimasi_starlink` | Optimasi Starlink (dibuat oleh DzaWrt, saklar utama OFF) | mati |
| `panel_dzawrt` | Panel DzaWrt | hidup |

- **modemdata tertanam pada cabang 25 (dilewati di 24, tidak ada .ipk)** (menu data modem LuCI, salinan vendor `files/root/dzawrt-apps-vendor/`), tanpa centang.
- **wwand auto-fix tertanam**: profil umum + manajer modem `wwand` menanam auto-fix panel DzaWrt (`dzawrt-wwan-autofix`, hotplug USB/usbmisc/net, init boot `S99`, usb-mode cleaner) dan mengaktifkannya sendiri saat boot pertama, termasuk bila panel dimatikan. Profil starlink ringan dan pilihan `modemmanager` tidak memasangnya.
- **ModemManager auto-fix tertanam**: profil umum + manajer modem `modemmanager` menanam auto-fix DzaWrt (`dzawrt-mm-autofix`, hotplug USB/usbmisc/net, init boot `S99`, usb-mode cleaner) dan mengaktifkannya sendiri saat boot pertama. Fungsinya mengutamakan deteksi QMI/MBIM/NCM untuk modem USB adapter: memastikan layanan ModemManager berjalan, memuat driver net modem, memperbaiki `device` interface ke sysfs path yang benar, mengubah interface PPP/3G (`ppp0`) menjadi proto `modemmanager` bila modem menyediakan port net QMI/MBIM/NCM (APN pengguna dipertahankan), dan membuat interface `wwan` bila belum ada. PPP hanya cadangan terakhir bila modem memang tidak punya QMI/MBIM/NCM. Profil starlink ringan dan pilihan `wwand` tidak memasangnya. Entri Huawei ME909s `12d1:15c1` dan Dell DW5821e `413c:81d7` juga dibuang dari `usb-mode.json` saat boot pertama.

### Modem QMI/NCM/MBIM yang entri usb-modeswitch-nya dihapus

Penjelasan untuk pemula: modem di daftar ini adalah kartu modem (M.2/mPCIe) yang dipakai lewat adapter USB. Kartu seperti ini tidak punya mode storage/CD-ROM, jadi tidak perlu di-switch. Di data usb-modeswitch, entri mereka bertuliskan `Configuration=0`, yang artinya "jangan disentuh, cari konfigurasi MBIM". Masalahnya, `usbmode` di OpenWrt tidak memahami arti khusus itu dan benar-benar menulis konfigurasi 0 ke modem. Akibatnya modem yang sudah dalam mode QMI/NCM/MBIM hilang, muncul lagi, lalu hilang lagi berputar-putar dan susah terdeteksi. Karena itu builder ini menghapus semua entri `"config": 0` dari `/etc/usb-mode.json` saat boot pertama dan saat modem dicolok. Entri dongle yang memang harus di-switch dari mode storage (berisi pesan switch/`msg`) tidak dihapus, karena dongle seperti itu justru butuh modeswitch agar modemnya muncul.

| ID USB | Modem | Protokol |
| --- | --- | --- |
| `12d1:1570` | Huawei ME906E | MBIM/NCM |
| `12d1:1571` | Huawei EM820W | NCM |
| `12d1:1572` | Huawei MU733 | NCM |
| `12d1:1573` | Huawei ME909u-521 | MBIM |
| `12d1:15bb` | Huawei ME936 | MBIM/NCM |
| `12d1:15c0` | Huawei ME906C | MBIM/NCM |
| `12d1:15c1` | Huawei ME906, ME909, ME909s | MBIM/NCM |
| `12d1:15f0` | Huawei MU736 | NCM |
| `12d1:1c25` | Huawei MU709s-2 | NCM |
| `413c:81a2` | Dell DW5806 | QMI/MBIM |
| `413c:81a3` | Dell DW5570 | QMI/MBIM |
| `413c:81a4` | Dell DW5570e | QMI/MBIM |
| `413c:81a8` | Dell DW5808 | QMI/MBIM |
| `413c:81b1` | Dell DW5809e | QMI/MBIM |
| `413c:81b3` | Dell DW5809e | QMI/MBIM |
| `413c:81d7` | Dell DW5821e | MBIM |
| `413c:81e0` | Dell DW5821e-eSIM | MBIM |
| `03f0:0857` | HP lt4220 | MBIM |
| `03f0:371d` | HP un2430 | QMI |
| `03f0:4b1d` | HP hs2434 | QMI/NCM |
| `03f0:4e1d` | HP lt4111 | QMI/MBIM |
| `03f0:521d` | HP hs3110 | QMI/NCM |
| `03f0:531d` | HP hs3120 | QMI/NCM |
| `03f0:541d` | HP hs3114 | QMI/NCM |
| `03f0:581d` | HP hs4112 | QMI/NCM |
| `03f0:631d` | HP lt4225 | MBIM |
| `03f0:641d` | HP lt4226 | MBIM |
| `03f0:681d` | HP lt4227 | MBIM |
| `03f0:911d` | HP lt4211 | MBIM |
| `03f0:931d` | HP lt4110 | QMI/MBIM |
| `03f0:9a1d` | HP lt4114 | QMI/MBIM |
| `03f0:9d1d` | HP lt4120 | QMI/MBIM |
| `03f0:a31d` | HP lt4132 | MBIM |

Pembersihannya generik berdasarkan pola `"config": 0`, bukan hanya daftar di atas, jadi ID kartu modem lain dengan pola yang sama di data yang lebih baru ikut bersih. Sierra Wireless EM/MC, Quectel EC/EM/RM, Fibocom, Telit, ZTE, dan Lenovo EM tidak punya entri `config: 0` di data usb-modeswitch, jadi tidak ada yang dihapus untuk mereka; entri switch dongle storage mereka tetap dipertahankan.

- Nikki/OpenClash/Tomato tersedia 24/25 (`.ipk` upstream terpaku SHA256 cabang 24, `.apk` cabang 25; Nikki v1.27.0). modemdata dan wwand hanya cabang 25; di 24 modemdata dilewati dan wwand otomatis diganti ModemManager (profil umum); profil starlink tanpa modem sama sekali, pilihan manajer modem diabaikan total.
- Aplikasi terpilih diunduh upstream terpaku SHA256, ditanam di overlay `/root/dzawrt-apps`, dan terpasang offline saat boot pertama; package panel/JarvisWrt/Optimasi Starlink dari Builder Package per format (`.ipk` 24, `.apk` 25) di `/root/dzawrt-packages`. Semua centang package mati = tidak unduh package.
- Dependensi resmi per aplikasi ditanam via ImageBuilder, sama daftar builder STB.
- Login LuCI pertama: user `root`, password `root` di http://192.168.1.1 — **WAJIB ganti password root segera** setelah login pertama.

## Nama kernel dan branding DzaWrt

Penjelasan untuk pemula: versi kernel pada `uname -r` adalah versi kernel sebenarnya (utsrelease) dari ImageBuilder OpenWrt Official/ImmortalWrt, bukan label bebas. Versi itu terikat ke folder modul `/lib/modules/<versi-kernel>`, vermagic setiap modul `.ko`, dan dependensi package kmod dari feed sumber yang sama. Menambah atau mengganti akhiran menjadi `-dzawrt` hanya dengan mengganti nama folder/file akan membuat kernel tidak menemukan modulnya dan modul ditolak karena vermagic tidak cocok. Nama itu hanya bisa diganti dengan aman bila kernel di-compile sendiri dari source dengan `CONFIG_LOCALVERSION=-dzawrt` lalu semua modul dan package kmod dibangun ulang mengikuti kernel baru itu; builder ini memakai ImageBuilder upstream siap pakai, jadi versi kernel upstream dipertahankan apa adanya agar boot, modem, dan sysupgrade tetap aman. Branding DzaWrt tampil di tempat yang aman: nama file image `dzawrt-nanopi-r5s-...`, hostname `Dza-Wrt`, banner `DzaWrt`, panel DzaWrt, dan catatan Release.

## Fitur utama
- Firmware OpenWrt kustom untuk board Rockchip dan STB Amlogic.
- Package panel, optimasi Starlink, dan remote OpenWrt.
- Build otomatis GitHub Actions dengan verifikasi SHA256.

## Fitur
- ImageBuilder resmi target `rockchip/armv8`, profil `friendlyarm_nanopi-r5s` (RK3568, 1x GbE + 2x 2.5GbE).
- Package modem dasar tertanam: USB modeswitch, QMI/MBIM/NCM/Huawei-NCM/CDC-Ether/RNDIS/CDC-Subset/CDC-EEM/Sierra/HSO, serial option/wwan/qualcomm/sierrawireless, ACM, uqmi/umbim, luci-proto-qmi/mbim/ncm, comgt/chat, rmnet (wwand), MHI (bus/pci-generic/net/wwan-ctrl/wwan-mbim) untuk modul PCIe/M.2, plus modemdata selalu pada cabang 25, dilewati di 24.
- **Adapter mandiri LAN-to-LAN** (modem/CPE 4G/5G keluar port LAN): colok kabel LAN modem ke port **WAN** R5S, WAN DHCP bawaan OpenWrt langsung dapat IP dari modem; tethering HP USB `tether_usb0` DHCP metric 20 juga disiapkan. Batas jujur: modem 5G tertentu butuh daya USB cukup dan mode USB yang benar di modulnya; belum teruji di semua modem/adapter asli.
- Catatan Release hasil build hanya berisi pembaruan perangkat: judul perangkat+profil+versi OpenWrt, "What's new" berbahasa Inggris, "Pembaruan" berbahasa Indonesia dengan isi yang sama, pilihan centang persis (profil, sumber/versi, rootfs, manajer modem, modemdata, dan centang aplikasi), lalu SHA256SUMS.
- Hasil `dzawrt-nanopi-r5s-<official/immortal>-<versi>-<ext4/squashfs>-sysupgrade.img.gz` (nama dibedakan per sumber+versi agar unduhan Official/ImmortalWrt tidak sama) dan `SHA256SUMS.txt` di Release baru bertag unik per profil+sumber+versi (`nanopi-r5s-umum-official-25.12.7-<tanggal>-run<id>`, `nanopi-r5s-starlink-official-25.12.7-<tanggal>-run<id>`, dan seterusnya); Release lama tetap tersimpan di GitHub; builder tidak pernah menghapus atau menimpa hasil apa pun, penghapusan hanya manual oleh pemilik repo.

## Cara kerja
1. Pilihan workflow divalidasi dulu (sumber cabang 24/25; Nikki/OpenClash 24 .ipk / 25 .apk; modemdata/wwand hanya cabang 25); kombinasi tidak didukung gagal jelas sebelum unduh.
2. ImageBuilder sumber terpilih diunduh dan SHA256-nya diverifikasi terhadap `sha256sums` resmi.
- Package DzaWrt terpilih (panel/JarvisWrt/Optimasi Starlink) wajib tertanam: diunduh langsung dari halaman Release Builder Package tanpa GitHub API (tidak kena rate limit API), API bertoken workflow hanya cadangan dengan retry; bila tetap gagal unduh, build gagal jelas dan tidak menerbitkan image tanpa package terpilih.
3. Overlay DzaWrt ditanam: hostname Dza-Wrt, zona Asia/Jakarta, NTP Indonesia, banner DzaWrt, entri modeswitch Huawei ME909s/DW5821E dihapus, tema Material, tethering HP usb0/eth1 metric 20 zona wan (eth1 hanya bila belum dipakai port bawaan), login root/root, aplikasi terpilih terpaku SHA256, modemdata selalu, package DzaWrt terpilih dari Builder Package.
4. Image dirakit dengan dependensi ImageBuilder per aplikasi terpilih, gzip diverifikasi, SHA256 dibuat, catatan release jujur sesuai pilihan ditulis.

## Cara pakai
1. Jalankan Builder Package dulu sampai Release per versi terbit (untuk panel/JarvisWrt/Optimasi Starlink).
2. Di repo ini: Actions → Builder NanoPi R5S → Run workflow → pilih sumber/versi, manajer modem, ukuran rootfs, dan centang aplikasi → Run workflow.
3. Download image dari Release sumber+versi yang dipilih (Official/ImmortalWrt tersimpan berdampingan, tidak saling menghapus), verifikasi SHA256 terhadap `SHA256SUMS.txt`.
4. Tulis ke microSD, uji boot dari microSD dulu, sambung kabel LAN, buka http://192.168.1.1, login root/root, langsung ganti password.
5. Cek menu aplikasi terpilih; log pasang boot pertama di `/root/dzawrt-apps/install.log` dan `/root/dzawrt-packages/install.log`.
6. JarvisWrt bila terpilih: lokal tanpa Tailscale; jauh wajib Tailscale di R5S dan HP/PC akun sama, jangan buka port publik.
7. AdGuard Home bila terpilih: selesaikan wizard, DNS port 5353 dan web UI port 3000. Sebelum wizard selesai DNS tetap normal lewat upstream WAN; dnsmasq (port 53) baru diarahkan otomatis ke AdGuard 127.0.0.1#5353 sesudah wizard selesai dan AdGuard menjawab, dan redirect itu dilepas bersih otomatis bila AdGuard mati.
8. eMMC hanya sesudah microSD terbukti stabil.

Dry-run lokal tanpa jaringan: `bash scripts/build-r5s.sh --dry-run official-25.12.7 1024 wwand nikki=true jarviswrt=true` mencetak rencana pilihan, package ImageBuilder, dan unduhan terpaku SHA256.

## Catatan penting / kelemahan
- Jangan campur upgrade antar sumber (official ↔ ImmortalWrt) dengan simpan pengaturan; pindah sumber = pasang bersih.
- Package ImmortalWrt memakai format cabang yang sama dari Builder Package, bukan build khusus ImmortalWrt.
- Nikki dan OpenClash jangan diaktifkan bersamaan; aktifkan satu saja. Tomato autostart bawaan mati.
- R5S tidak punya WiFi internal; perlu AP terpisah.
- Build hijau bukan bukti boot hardware; uji microSD wajib. Modem belum teruji di hardware R5S asli.
- Password bawaan root/root hanya login pertama, wajib diganti segera.

## Dukungan
Laporkan masalah lewat Issues repo ini dengan pilihan workflow (sumber/versi, manajer modem, rootfs, aplikasi terpilih), log, dan foto port/LED bila gagal boot.

DzaWrt — OpenWrt builder & developer mandiri untuk STB Amlogic, board Rockchip, dan jaringan rumahan.


## Optimasi Starlink (dibuat oleh DzaWrt)

Package `optimasi-starlink` + `luci-app-optimasi-starlink` 1.0-r7, pilihan bawaan mati, saklar utama OFF. Setiap optimasi bisa ON/OFF sendiri: SQM cake, DNS Google + Quad9 (dilewati bila AdGuard Home aktif), rute dish siap bypass, MTU aman, pantau dish. Menu LuCI Services → Optimasi Starlink, bahasa Indonesia. Backend rpcd dipasang urutan dependensi, di-chmod executable, dan objek ubus diverifikasi sesudah rpcd reload (perbaikan RPCError Object not found). Kelemahan: kecepatan SQM wajib disesuaikan paket Starlink; pantau dish hanya cek jangkauan 192.168.100.1, bukan telemetri resmi; belum terbukti di hardware Starlink asli.

JarvisWrt terpilih: package Tailscale terpasang otomatis, saklar Remote tetap OFF, login manual dengan `tailscale up`.

Profil build NanoPi: **umum** seperti biasa, atau **starlink** (tanpa manajer modem/modemdata, tethering HP USB tetap, dish colok LAN ke WAN; aplikasi mengikuti centang persis — yang tidak dicentang, termasuk Panel DzaWrt/JarvisWrt/Optimasi Starlink/AdGuard Home, benar-benar tidak masuk image). Release dan nama file terpisah per profil.

Terminal web `ttyd` + `luci-app-ttyd` tertanam di semua profil (umum dan starlink) dan cabang (24 dan 25): menu LuCI Services > Terminal, hanya dari LAN dan login root wajib password. Attended Sysupgrade `luci-app-attendedsysupgrade` juga tertanam di semua profil dan cabang: menu LuCI System > Attended Sysupgrade. Peringatan: menu itu memakai ASU resmi upstream, jadi upgrade lewat menu tersebut menghasilkan image resmi OpenWrt/ImmortalWrt dan package DzaWrt custom (panel, JarvisWrt, Optimasi Starlink, auto-fix modem) bisa hilang; menu itu pilihan pengguna, bukan jalur upgrade DzaWrt utama. Jalur upgrade DzaWrt utama tetap image Release builder ini. Tiny File Manager adalah pilihan centang workflow (bawaan on; menu NAS > Tiny File Manager). Tidak dicentang berarti PHP dan file TinyFM tidak masuk rootfs, image lebih ringan. Auth Tiny File Manager mati bawaan (use_auth=0) sejak boot pertama, tanpa login admin/admin terpisah; menu LuCI tetap di balik login LuCI, tetapi akses langsung /tinyfilemanager/ dari LAN ikut terbuka tanpa login, jadi jangan buka port web router ke WAN. Daftar file root langsung tampil habis flash (root_path langsung '/.', scandir tanpa gerbang is_readable, stat baris file cast aman, cache translasi, php.ini memory_limit 16M + session.save_path /tmp + log error PHP /tmp/php-error.log).
- DNS bawaan memakai dnsmasq-full meneruskan ke upstream WAN (atau AdGuard Home bila dipilih dan diaktifkan); https-dns-proxy tidak disertakan.
- Package aplikasi/utilitas disamakan dengan builder STB HG680P (paritas): LuCI + tema Material, ttyd, Attended Sysupgrade, php8 Tiny File Manager (pilihan centang, bawaan on), WiFi USB rtl8xxxu/RTL8188FU, dnsmasq-full, nftables/iptables-nft/ip6tables-nft/iptables-mod-filter, ip-full, bash, yq, kmod tun/dummy/inet-diag/nft, coreutils, utilitas disk/filesystem (blkid, block-mount, fdisk, parted, lsblk, losetup, resize2fs, dosfstools, e2fsprogs, mkf2fs, kmod-fs-ext4/exfat/ntfs3, kmod-usb-storage-uas), tethering iPhone (kmod-usb-net-ipheth, usbmuxd, libimobiledevice), htop/nano/parted/e2fsprogs/fdisk/lsblk/resize2fs/dosfstools (satu pilihan centang alat tambahan, bawaan on), tar, wget-ssl, picocom, inotifywait, ppp/pppoe, zoneinfo-asia, dan aplikasi pilihan yang sama (Nikki/OpenClash/Tomato/AdGuard Home/JarvisWrt/panel DzaWrt/Optimasi Starlink/modemdata/wwand/ModemManager). Yang berbeda hanya package sistem/perangkat: kernel dan kmod board rockchip (kmod-r8169, kmod-gpio-button-hotplug, kmod-nft-offload), uboot-envtools, partx-utils, dan package base ImageBuilder. Profil starlink ringan tetap tanpa package/manajer modem dan modemdata sesuai desain profilnya. https-dns-proxy tidak disertakan.
Deteksi versi otomatis: dropdown workflow GitHub bersifat statis (tidak bisa berubah sendiri), jadi dropdown menyebut patch persis terbaru saat ini — **official-25.12.7** (bawaan) / **official-24.10.8**. Nilai itu minimum, bukan terpaku: saat Run, builder memeriksa rilis resmi OpenWrt (sama seperti yang tampil di firmware-selector.openwrt.org / downloads.openwrt.org) dan memakai patch stabil terbaru yang ImageBuilder-nya benar tersedia — bila 25.12.8 sudah rilis, build otomatis memakai official-25.12.8 walaupun dropdown masih tertulis official-25.12.7, dan nama file image, tag/judul Release, serta catatan Release menyebut versi persis hasil deteksi itu (mis. `dzawrt-nanopi-r5s-umum-official-25.12.8-...`, tag `nanopi-r5s-umum-official-25.12.8-...`). Minimum tidak pernah di bawah 25.12.7 / 24.10.8. Bila deteksi gagal, build berhenti dengan pesan error jelas menyebut sumber yang gagal — tidak diam-diam memakai versi lama. Perbaiki lewat cek sumber resmi atau sumber cadangan `DZAWRT_VERSION_SOURCES`. ImmortalWrt tetap versi persis terpilih (25.12.2 / 24.10.7).

## Lisensi

Kode DzaWrt di repositori ini dilisensikan di bawah GNU General Public License v3.0 (GPL-3.0), lihat file `LICENSE`. Komponen pihak ketiga yang dipakai atau dibundel tetap tunduk pada lisensi masing-masing.
