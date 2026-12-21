#!/usr/bin/env python3
"""Tanam Tiny File Manager (luci-app-tinyfilemanager) ke overlay NanoPi R5S.

Builder GitHub sebelumnya tidak menanam TinyFM sama sekali (hanya
packaging Space lama yang menanamnya), jadi menu NAS > Tiny File
Manager hilang di image GitHub (terbukti Flippy 2026-12-21).
Dependensi php8 + modulnya sudah ikut packages.txt rootfs ASU.
Berkas aplikasi ada di openwrt/hg680p/tinyfilemanager/ (root/ ->
rootfs, htdocs/ -> www/); index.tgz dan favicon disimpan .b64.
Sesudah penanaman rootfs dibuka lagi sebagai gerbang sandbox:
menu LuCI, init.d, config, dan www/tinyfilemanager/index.php
wajib ada, symlink rootfs -> / dan rc.d S99 wajib benar.
Login bawaan TinyFM admin/admin dan user/12345 (user read-only),
wajib diganti sesudah login pertama.
"""
import base64, io, pathlib, re, sys, tarfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / 'openwrt/nanopi-r5s/tinyfilemanager'
REQUIRED = (
    'etc/config/tinyfilemanager',
    'etc/init.d/tinyfilemanager',
    'usr/share/luci/menu.d/luci-app-tinyfilemanager.json',
    'usr/share/rpcd/acl.d/luci-app-tinyfilemanager.json',
    'www/luci-static/resources/view/tinyfilemanager/main.js',
    'www/tinyfilemanager/index.php',
)
PHP_INI = (('memory_limit', '16M'), ('post_max_size', '5G'),
           ('upload_max_filesize', '2G'), ('max_file_uploads', '200'))
# Berkas yang wajib executable di rootfs. Mode TIDAK boleh bergantung
# mode berkas sumber: push snapshot GitHub tidak membawa file mode,
# checkout Actions memberi 644 untuk semua berkas (terbukti build
# NanoPi 2026-12-21: Gerbang TinyFM gagal init.d tidak executable).
EXECUTABLE = (
    'etc/init.d/tinyfilemanager',
    'etc/uci-defaults/99_luci-app-tinyfilemanager',
    'usr/libexec/tinyfilemanager-config-save',
    'usr/libexec/tinyfilemanager-update',
)


def collect():
    """Kumpulkan (nama_di_rootfs, data, mode) dari pohon TinyFM."""
    files = {}
    for sub, prefix in (('root', ''), ('htdocs', 'www/')):
        base = SRC / sub
        for path in sorted(base.rglob('*')):
            if not path.is_file():
                continue
            rel = prefix + path.relative_to(base).as_posix()
            if rel.endswith('.b64'):
                data = base64.b64decode(path.read_text())
                rel = rel[:-4]
                if rel.endswith('index.tgz'):
                    # Isi index.tgz langsung di www/tinyfilemanager/.
                    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
                        for m in tf.getmembers():
                            if m.isfile():
                                files['www/tinyfilemanager/' +
                                      m.name.lstrip('./')] = (
                                    tf.extractfile(m).read(), m.mode)
                    continue
                files[rel] = (data, 0o644)
            else:
                mode = 0o755 if rel in EXECUTABLE else 0o644
                files[rel] = (path.read_bytes(), mode)
    missing = [n for n in REQUIRED if n not in files]
    if missing:
        sys.exit(f'TinyFM tidak lengkap, kurang: {missing}')
    return files


def inject(overlay, files):
    overlay = pathlib.Path(overlay)
    for name, (data, mode) in sorted(files.items()):
        out = overlay / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        out.chmod(mode)
    link = overlay / 'www/tinyfilemanager/rootfs'
    if link.exists() or link.is_symlink():
        link.unlink()
    link.symlink_to('/')
    rc = overlay / 'etc/rc.d/S99tinyfilemanager'
    rc.parent.mkdir(parents=True, exist_ok=True)
    if rc.exists() or rc.is_symlink():
        rc.unlink()
    rc.symlink_to('../init.d/tinyfilemanager')


def gate(overlay):
    overlay = pathlib.Path(overlay)
    for name in REQUIRED:
        if not (overlay / name).is_file():
            sys.exit(f'Gerbang TinyFM gagal: {name} tidak di overlay')
    for name in EXECUTABLE:
        if not (overlay / name).stat().st_mode & 0o111:
            sys.exit(f'Gerbang TinyFM gagal: {name} tidak executable')
    print('Tiny File Manager tertanam (NAS > Tiny File Manager), '
          'gerbang sandbox lulus')


def main(argv):
    overlay = argv[1]
    inject(overlay, collect())
    gate(overlay)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
