#!/usr/bin/env python3
"""Tanam Tiny File Manager ke overlay NanoPi R5S, lalu gerbang sandbox.
Sumber openwrt/nanopi-r5s/tinyfilemanager/ (.b64 untuk index.tgz/favicon).
php.ini dipatch saat boot pertama sama seperti STB: memory_limit bawaan
OpenWrt 8M membuat daftar file root blank (fatal di tengah render).
Login bawaan admin/admin dan user/12345 wajib diganti.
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
# Mode executable dipaksa: checkout GitHub memberi 644 semua.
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
    # Patch php.ini boot pertama (overlay tidak bisa menimpa php.ini
    # package tanpa mengganti seluruh isinya). Tanpa ini memory_limit
    # bawaan 8M dan daftar file TinyFM blank seperti laporan NanoPi.
    sed = '; '.join(
        f"sed -i 's|^{k} *=.*|{k} = {v}|' /etc/php.ini"
        for k, v in PHP_INI)
    script = ('#!/bin/sh\n'
              '# TinyFM: samakan php.ini dengan STB HG680P.\n'
              '[ -f /etc/php.ini ] && { ' + sed + '; }\n'
              '# Symlink rootfs wajib ada agar daftar file root tampil.\n'
              '[ -L /www/tinyfilemanager/rootfs ] || '
              'ln -sfn / /www/tinyfilemanager/rootfs\n'
              'exit 0\n')
    files['etc/uci-defaults/98-tinyfilemanager-phpini'] = (
        script.encode(), 0o755)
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
    link = overlay / 'www/tinyfilemanager/rootfs'
    if not link.is_symlink() or link.readlink().as_posix() != '/':
        sys.exit('Gerbang TinyFM gagal: symlink rootfs salah')
    rc = overlay / 'etc/rc.d/S99tinyfilemanager'
    if not rc.is_symlink() or \
            rc.readlink().as_posix() != '../init.d/tinyfilemanager':
        sys.exit('Gerbang TinyFM gagal: symlink rc.d salah')
    phpini = overlay / 'etc/uci-defaults/98-tinyfilemanager-phpini'
    if not phpini.is_file() or not phpini.stat().st_mode & 0o111:
        sys.exit('Gerbang TinyFM gagal: patch php.ini tidak ada')
    txt = phpini.read_text()
    for key, val in PHP_INI:
        if f'{key} = {val}' not in txt:
            sys.exit(f'Gerbang TinyFM gagal: php.ini {key} tidak dipatch')
    print('Tiny File Manager tertanam (NAS > Tiny File Manager), '
          'gerbang sandbox lulus')


def main(argv):
    overlay = argv[1]
    inject(overlay, collect())
    gate(overlay)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
