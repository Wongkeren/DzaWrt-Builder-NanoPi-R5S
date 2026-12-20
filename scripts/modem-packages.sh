#!/usr/bin/env bash
# Package modem dasar + manajer terpilih. Tidak pernah dua-duanya.
# Pemakaian: bash scripts/modem-packages.sh wwand|modemmanager
set -euo pipefail
DASAR="usb-modeswitch kmod-usb-net-qmi-wwan kmod-usb-net-cdc-mbim kmod-usb-net-cdc-ncm kmod-usb-net-huawei-cdc-ncm kmod-usb-net-cdc-ether kmod-usb-net-rndis kmod-usb-serial-option kmod-usb-serial-wwan kmod-usb-serial-qualcomm kmod-usb-acm kmod-usb-storage comgt chat uqmi umbim usbutils"
case "${1:-}" in
  wwand) echo "$DASAR ucode-mod-struct ucode-mod-digest kmod-rmnet" ;;
  modemmanager) echo "$DASAR modemmanager luci-proto-modemmanager" ;;
  *) echo "Manajer modem tidak dikenal: ${1:-}" >&2; exit 1 ;;
esac
