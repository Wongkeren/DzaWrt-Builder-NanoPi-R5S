# Builder NanoPi R5S — DzaWrt

Dibuat oleh **DzaWrt** — builder dan developer OpenWrt mandiri untuk STB Amlogic, board Rockchip, dan jaringan rumahan.

Builder firmware NanoPi R5S cabang 24 dan 25 saja, dengan pilihan workflow yang sama persis dengan builder STB: sumber/versi, manajer modem, ukuran rootfs, dan centang aplikasi. Hasil `.img.gz` + `SHA256SUMS.txt` + catatan release yang mencerminkan isi build terpilih, siap uji microSD lewat GitHub Actions.

## Pilihan workflow (Run workflow)

| Pilihan | Isi | Bawaan |
|---|---|---|
| `sumber` | `official-24.10.8`, `official-25.12.6`, `immortal-24.10.7`, `immortal-25.12.2` | `official-25.12.6` |
| `profil` | `umum` seperti biasa; `starlink` ringan khusus Starlink (Optimasi Starlink + AdGuard Home + JarvisWrt/Tailscale + Panel DzaWrt, tanpa modem) | `umum` |
| `manajer_modem` | **Hanya profil umum**: `wwand` atau `modemmanager` (pilih satu). **Profil starlink abaikan saja (skip)** — pilihan ini tidak dipakai dan tidak menggagalkan build, termasuk wwand di cabang 24 | `wwand` |
| `rootfs_mib` | `512`, `1024`, `2048`, `4096` MiB | `1024` |
| `nikki` | Nikki + core mihomo-meta (24 .ipk, 25 .apk) | mati |
| `openclash` | OpenClash + core clash_meta (24 .ipk, 25 .apk) | mati |
| `tomato` | Tomato Tunnel + add-on xray (24 .ipk, 25 .apk) | mati |
| `adguard` | AdGuard Home (package ImageBuilder `adguardhome` + `luci-app-adguardhome`) | mati |
| `jarviswrt` | JarvisWrt remote (saklar Remote bawaan OFF) | mati |
| `optimasi_starlink` | Optimasi Starlink (dibuat oleh DzaWrt, master OFF) | mati |
| `control_manager` | Control Manager penyaring DNS (dibuat oleh DzaWrt, saklar utama bawaan OFF, profil umum saja; profil starlink memaksanya mati) | mati |
| `panel_dzawrt` | Panel DzaWrt | hidup |

- **modemdata tertanam pada cabang 25 (dilewati di 24, tidak ada .ipk)** (menu data modem LuCI, salinan vendor `files/root/dzawrt-apps-vendor/`), tanpa centang.
- Nikki/OpenClash/Tomato tersedia 24/25 (`.ipk` upstream terpaku SHA256 cabang 24, `.apk` cabang 25; Nikki v1.27.0). modemdata dan wwand hanya cabang 25; di 24 modemdata dilewati dan wwand otomatis diganti ModemManager (profil umum); profil starlink tanpa modem sama sekali, pilihan manajer modem diabaikan total.
- Aplikasi terpilih diunduh upstream terpaku SHA256, ditanam di overlay `/root/dzawrt-apps`, dan terpasang offline saat boot pertama; package panel/JarvisWrt/Optimasi Starlink/Control Manager dari Builder Package per format (`.ipk` 24, `.apk` 25) di `/root/dzawrt-packages`. Semua centang package mati = tidak unduh package.
- Dependensi resmi per aplikasi ditanam via ImageBuilder, sama daftar builder STB.
- Login LuCI pertama: user `root`, password `root` di http://192.168.1.1 — **WAJIB ganti password root segera** setelah login pertama.

## Keahlian
- Firmware OpenWrt kustom untuk board Rockchip dan STB Amlogic.
- Package panel, optimasi Starlink, penyaring DNS Control Manager, dan remote OpenWrt.
- Build otomatis GitHub Actions dengan verifikasi SHA256.

## Fitur
- ImageBuilder resmi target `rockchip/armv8`, profil `friendlyarm_nanopi-r5s` (RK3568, 1x GbE + 2x 2.5GbE).
- Package modem dasar tertanam: USB modeswitch, QMI/MBIM/NCM/Huawei-NCM/CDC-Ether/RNDIS/CDC-Subset/CDC-EEM/Sierra/HSO, serial option/wwan/qualcomm/sierrawireless, ACM, uqmi/umbim, luci-proto-qmi/mbim/ncm, comgt/chat, rmnet (wwand), MHI (bus/pci-generic/net/wwan-ctrl/wwan-mbim) untuk modul PCIe/M.2, plus modemdata selalu pada cabang 25, dilewati di 24.
- **Adapter mandiri LAN-to-LAN** (modem/CPE 4G/5G keluar port LAN): colok kabel LAN modem ke port **WAN** R5S, WAN DHCP bawaan OpenWrt langsung dapat IP dari modem; tethering HP USB `tether_usb0` DHCP metric 20 juga disiapkan. Batas jujur: modem 5G tertentu butuh daya USB cukup dan mode USB yang benar di modulnya; belum teruji di semua modem/adapter asli.
- Catatan release hasil build mencerminkan pilihan persis: sumber/versi, partisi rootfs, aplikasi terpilih dan tidak terpilih, manajer modem, modemdata, update, kelemahan/belum teruji, syarat + langkah step by step, dan login root/root wajib ganti.
- Hasil `dzawrt-nanopi-r5s-<official/immortal>-<versi>-<ext4/squashfs>-sysupgrade.img.gz` (nama dibedakan per sumber+versi agar unduhan Official/ImmortalWrt tidak sama) dan `SHA256SUMS.txt` di Release terpisah per sumber+versi (`latest-nanopi-r5s-official-25.12.6`, `latest-nanopi-r5s-official-24.10.8`, `latest-nanopi-r5s-immortal-25.12.2`, `latest-nanopi-r5s-immortal-24.10.7`); build Official tidak menghapus ImmortalWrt dan versi lain tidak dihapus, hanya sumber+versi yang sama yang terganti terbaru.

## Cara kerja
1. Pilihan workflow divalidasi dulu (sumber cabang 24/25; Nikki/OpenClash 24 .ipk / 25 .apk; modemdata/wwand hanya cabang 25); kombinasi tidak didukung gagal jelas sebelum unduh.
2. ImageBuilder sumber terpilih diunduh dan SHA256-nya diverifikasi terhadap `sha256sums` resmi.
3. Overlay DzaWrt ditanam: hostname Dza-Wrt, zona Asia/Jakarta, NTP Indonesia, banner DzaWrt, entri modeswitch Huawei ME909s/DW5821E dihapus, tema Material, tethering HP usb0/eth1 metric 20 zona wan (eth1 hanya bila belum dipakai port bawaan), login root/root, aplikasi terpilih terpaku SHA256, modemdata selalu, package DzaWrt terpilih dari Builder Package.
4. Image dirakit dengan dependensi ImageBuilder per aplikasi terpilih, gzip diverifikasi, SHA256 dibuat, catatan release jujur sesuai pilihan ditulis.

## Cara pakai
1. Jalankan Builder Package dulu sampai Release per versi terbit (untuk panel/JarvisWrt/Optimasi Starlink/Control Manager).
2. Di repo ini: Actions → Builder NanoPi R5S → Run workflow → pilih sumber/versi, manajer modem, ukuran rootfs, dan centang aplikasi → Run workflow.
3. Download image dari Release sumber+versi yang dipilih (Official/ImmortalWrt tersimpan berdampingan, tidak saling menghapus), verifikasi SHA256 terhadap `SHA256SUMS.txt`.
4. Tulis ke microSD, uji boot dari microSD dulu, sambung kabel LAN, buka http://192.168.1.1, login root/root, langsung ganti password.
5. Cek menu aplikasi terpilih; log pasang first-boot di `/root/dzawrt-apps/install.log` dan `/root/dzawrt-packages/install.log`.
6. JarvisWrt bila terpilih: lokal tanpa Tailscale; jauh wajib Tailscale di R5S dan HP/PC akun sama, jangan buka port publik.
7. AdGuard Home bila terpilih: selesaikan wizard, DNS port 5353 dan web UI port 3000.
8. Control Manager bila terpilih (profil umum saja): saklar utama bawaan OFF, reboot dulu pastikan LuCI normal, lalu nyalakan manual di LuCI Services → Control Manager. Jangan nyalakan bersamaan dengan AdGuard Home.
9. eMMC hanya sesudah microSD terbukti stabil.

Dry-run lokal tanpa jaringan: `bash scripts/build-r5s.sh --dry-run official-25.12.6 1024 wwand nikki=true jarviswrt=true` mencetak rencana pilihan, package ImageBuilder, dan unduhan terpaku SHA256.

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

Package `optimasi-starlink` + `luci-app-optimasi-starlink` 1.0-r1, pilihan bawaan mati, master switch OFF. Setiap optimasi bisa ON/OFF sendiri: SQM cake, DNS Google + Quad9 (dilewati bila AdGuard Home aktif), rute dish siap bypass, MTU aman, pantau dish. Menu LuCI Services → Optimasi Starlink, bahasa Indonesia. Kelemahan: kecepatan SQM wajib disesuaikan paket Starlink; pantau dish hanya cek jangkauan 192.168.100.1, bukan telemetri resmi; belum terbukti di hardware Starlink asli.

JarvisWrt terpilih: package Tailscale terpasang otomatis, saklar Remote tetap OFF, login manual dengan `tailscale up`.

## Control Manager (dibuat oleh DzaWrt)

Package `control-manager` + `luci-app-control-manager` 1.0-r1, pilihan bawaan mati dan hanya profil umum (profil starlink memaksanya mati, isi starlink tetap Optimasi Starlink + AdGuard Home + JarvisWrt/Tailscale + Panel DzaWrt tanpa modem). Penyaring DNS ringan bahasa Indonesia ramah HP: dashboard, query log, filters/blocklist, blokir per perangkat per kategori plus jadwal, dan pengaturan DNS upstream. Menu LuCI Services → Control Manager. Saklar utama bawaan OFF berarti install dan reboot diam total; nyalakan manual sesudah LuCI terbukti normal, master OFF melepas filter dan internet langsung normal. Dependensinya (dnsmasq-full, nftables, https-dns-proxy, curl, ca-bundle, jsonfilter, coreutils-timeout) sudah tertanam di image dasar. Kelemahan: belum terbukti di hardware R5S asli; aplikasi VPN/DoH pribadi di perangkat dapat melewati filter DNS; jangan nyalakan bersamaan dengan AdGuard Home, pilih satu penyaring DNS.


Profil build NanoPi: **umum** seperti biasa, atau **starlink** ringan khusus Starlink (Optimasi Starlink + AdGuard Home + JarvisWrt/Tailscale + Panel DzaWrt saja; package/manajer modem dan modemdata tidak masuk, dish colok LAN ke WAN). Release dan nama file terpisah per profil.

Tiny File Manager tertanam (menu NAS > Tiny File Manager, login bawaan admin/admin wajib diganti). Dongle WiFi USB RTL8188FU didukung driver rtl8xxxu + firmware + wpad (R5S tanpa WiFi internal, belum teruji hardware). Package DzaWrt boot pertama diverifikasi dan rpcd di-restart agar menu LuCI package tidak RPCError Object not found.
