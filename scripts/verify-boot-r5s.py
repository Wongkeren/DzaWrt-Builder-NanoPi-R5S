#!/usr/bin/env python3
"""Verifikasi struktur boot image NanoPi R5S sebelum Release terbit.

Image sysupgrade Rockchip adalah disk image utuh: MBR, idbloader
(RKNS) di 32K, U-Boot FIT di 8M, partisi boot ext2 berisi
kernel.img + boot.scr, partisi rootfs ext4/squashfs. Salah satu
hilang = image tidak akan boot dari microSD maupun eMMC, build
gagal jelas di sini, bukan di perangkat pengguna.
Pemakaian: verify-boot-r5s.py <image.img.gz> [...]
"""
import pathlib
import struct
import sys


def baca(path):
    data = pathlib.Path(path).read_bytes()
    if data[:2] == b'\x1f\x8b':
        # Metadata sysupgrade menempel sesudah gzip; baca anggota
        # gzip pertama saja, ekor metadata diabaikan.
        import zlib
        return zlib.decompressobj(31).decompress(data)
    return data


def cek(path):
    d = baca(path)
    galat = []
    if len(d) < 128 * 1024 * 1024:
        galat.append(f'ukuran terlalu kecil: {len(d)} byte')
    if d[510:512] != b'\x55\xaa':
        galat.append('tanda MBR 0x55AA tidak ada')
    if d[64 * 512:64 * 512 + 4] != b'RKNS':
        galat.append('idbloader RKNS di 32K tidak ada')
    if d[16384 * 512:16384 * 512 + 4] != b'\xd0\x0d\xfe\xed':
        galat.append('U-Boot FIT di 8M tidak ada')
    partisi = []
    for i in range(4):
        e = d[446 + i * 16:446 + (i + 1) * 16]
        mulai, sektor = struct.unpack('<II', e[8:16])
        if sektor:
            partisi.append((mulai, sektor))
    if len(partisi) < 2:
        galat.append(f'partisi kurang dari 2: {partisi}')
    else:
        boot_mulai, boot_sektor = partisi[0]
        boot = d[boot_mulai * 512:(boot_mulai + boot_sektor) * 512]
        if boot[1080:1082] != b'\x53\xef':
            galat.append('partisi boot bukan ext2/ext4')
        for nama in (b'kernel.img', b'boot.scr'):
            if nama not in boot:
                galat.append(f'{nama.decode()} tidak ada di partisi boot')
        root_mulai = partisi[1][0] * 512
        root = d[root_mulai:root_mulai + 2048]
        if root[:4] != b'hsqs' and root[1080:1082] != b'\x53\xef':
            galat.append('rootfs bukan squashfs/ext4')
    if galat:
        print(f'GAGAL {path}: ' + '; '.join(galat))
        return False
    print(f'OK boot image {path}: MBR+RKNS+U-Boot+kernel.img+boot.scr+rootfs')
    return True


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(0 if all(cek(p) for p in sys.argv[1:]) else 1)
