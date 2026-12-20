# Builder NanoPi R5S — DzaWrt

Dibuat oleh **DzaWrt** — builder dan developer OpenWrt mandiri untuk STB Amlogic, board Rockchip, dan jaringan rumahan.

Builder firmware NanoPi R5S dengan pilihan workflow yang sama persis dengan builder STB: sumber/versi, manajer modem, ukuran rootfs, dan centang aplikasi. Hasil `.img.gz` + `SHA256SUMS.txt` + catatan release yang mencerminkan isi build terpilih, siap uji microSD lewat GitHub Actions.

## Pilihan workflow (Run workflow)

| Pilihan | Isi | Bawaan |
|---|---|---|
| `sumber` | `official-24.10.8`, `official-25.12.6`, `immortal-24.10.7`, `immortal-25.12.2`, `immortal-23.05.7` | `official-25.12.6` |
| `manajer_modem` | `wwand` atau `modemmanager` (pilih satu, tidak dua-duanya) | `wwand` |
| `rootfs_mib` | `512`, `1024`, `2048`, `4096` MiB | `1024` |
| `nikki` | Nikki + core mihomo-meta (23/24/25; .ipk upstream 23/24) | mati |
| `openclash` | OpenClash + core clash_meta (23/24/25; .ipk upstream 23/24) | mati |
| `tomato` | Tomato Tunnel + add-on xray (`.apk` cabang 25, `.ipk` cabang 23/24) | mati |
| `adguard` | AdGuard Home (package ImageBuilder `adguardhome` + `luci-app-adguardhome`) | mati |
| `dzaparental` | dzaparental parental control + LuCI | mati |
| `jarviswrt` | JarvisWrt remote (saklar Remote bawaan OFF) | mati |
| `panel_dzawrt` | Panel DzaWrt | hidup |

- **modemdata tertanam pada cabang 25 (dilewati di 23/24, tidak ada .ipk)** (menu data modem LuCI, salinan vendor `files/root/dzawrt-apps-vendor/`), tanpa centang.
- Nikki/OpenClash/Tomato tersedia 23/24/25 (`.ipk` upstream terpaku SHA256 cabang 23/24, `.apk` cabang 25; Nikki 23.05 v1.25.0 karena release terbaru tidak lagi menerbitkan asset 23.05, Nikki 24.10/25 v1.27.0). modemdata dan wwand hanya cabang 25; di 23/24 modemdata dilewati dengan peringatan dan manajer modem wajib ModemManager (wwand di sana gagal jelas sebelum unduh).
- Aplikasi terpilih diunduh upstream terpaku SHA256, ditanam di overlay `/root/dzawrt-apps`, dan terpasang offline saat boot pertama; package dzaparental/panel/JarvisWrt dari Builder Package per format (`.ipk` 23/24, `.apk` 25) di `/root/dzawrt-packages`. Semua centang package mati = tidak unduh package.
- Dependensi resmi per aplikasi ditanam via ImageBuilder, sama daftar builder STB.
- Login LuCI pertama: user `root`, password `root` di http://192.168.1.1 — **WAJIB ganti password root segera** setelah login pertama.

## Keahlian
- Firmware OpenWrt kustom untuk board Rockchip dan STB Amlogic.
- Package parental control, panel, dan remote OpenWrt.
- Build otomatis GitHub Actions dengan verifikasi SHA256.

## Fitur
- ImageBuilder resmi target `rockchip/armv8`, profil `friendlyarm_nanopi-r5s` (RK3568, 1x GbE + 2x 2.5GbE).
- Package modem dasar tertanam: USB modeswitch, QMI/MBIM/NCM/RNDIS, serial/ACM, uqmi/umbim, plus modemdata selalu pada cabang 25, dilewati di 23/24.
- Catatan release hasil build mencerminkan pilihan persis: sumber/versi, partisi rootfs, aplikasi terpilih dan tidak terpilih, manajer modem, modemdata, update, kelemahan/belum teruji, syarat + langkah step by step, dan login root/root wajib ganti.
- Hasil `.img.gz` ext4 + squashfs dan `SHA256SUMS.txt` di Release `latest-nanopi-r5s`; release lama terganti terbaru.

## Cara kerja
1. Pilihan workflow divalidasi dulu (termasuk cabang 25 untuk Nikki/OpenClash/modemdata/wwand); kombinasi tidak didukung gagal jelas sebelum unduh.
2. ImageBuilder sumber terpilih diunduh dan SHA256-nya diverifikasi terhadap `sha256sums` resmi.
3. Overlay DzaWrt ditanam: hostname Dza-Wrt, zona Asia/Jakarta, login root/root, aplikasi terpilih terpaku SHA256, modemdata selalu, package DzaWrt terpilih dari Builder Package.
4. Image dirakit dengan dependensi ImageBuilder per aplikasi terpilih, gzip diverifikasi, SHA256 dibuat, catatan release jujur sesuai pilihan ditulis.

## Cara pakai
1. Jalankan Builder Package dulu sampai Release per versi terbit (untuk dzaparental/panel/JarvisWrt).
2. Di repo ini: Actions → Builder NanoPi R5S → Run workflow → pilih sumber/versi, manajer modem, ukuran rootfs, dan centang aplikasi → Run workflow.
3. Download image dari Release, verifikasi SHA256 terhadap `SHA256SUMS.txt`.
4. Tulis ke microSD, uji boot dari microSD dulu, sambung kabel LAN, buka http://192.168.1.1, login root/root, langsung ganti password.
5. Cek menu aplikasi terpilih; log pasang first-boot di `/root/dzawrt-apps/install.log` dan `/root/dzawrt-packages/install.log`.
6. JarvisWrt bila terpilih: lokal tanpa Tailscale; jauh wajib Tailscale di R5S dan HP/PC akun sama, jangan buka port publik.
7. AdGuard Home bila terpilih: selesaikan wizard, DNS port 5353 dan web UI port 3000.
8. eMMC hanya sesudah microSD terbukti stabil.

Dry-run lokal tanpa jaringan: `bash scripts/build-r5s.sh --dry-run official-25.12.6 1024 wwand nikki=true dzaparental=true` mencetak rencana pilihan, package ImageBuilder, dan unduhan terpaku SHA256.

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

Package `optimasi-starlink` + `luci-app-optimasi-starlink` 1.0-r1, pilihan bawaan mati, master switch OFF. Setiap optimasi bisa ON/OFF sendiri: SQM cake, DNS Google + Quad9 (dilewati bila AdGuard Home/dzaparental aktif), rute dish siap bypass, MTU aman, pantau dish. Menu LuCI Services → Optimasi Starlink, bahasa Indonesia. Kelemahan: kecepatan SQM wajib disesuaikan paket Starlink; pantau dish hanya cek jangkauan 192.168.100.1, bukan telemetri resmi; belum terbukti di hardware Starlink asli.
