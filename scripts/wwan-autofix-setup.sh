#!/bin/sh
# DzaWrt - aktifkan auto-fix wwand tertanam (idempotent, boot pertama).
R="${DZAWRT_ROOT:-}"
mkdir -p "$R/root/.dzawrt-files/wwan" "$R/etc/hotplug.d/usbmisc" \
  "$R/etc/hotplug.d/net" "$R/etc/rc.d"
for f in usr/sbin/dzawrt-wwan-autofix usr/sbin/dzawrt-wwan-usbmode \
         usr/sbin/dzawrt-wwan-tool etc/init.d/dzawrt-wwan-autofix \
         etc/hotplug.d/usb/99-dzawrt-wwan; do
  [ -f "$R/$f" ] && chmod 755 "$R/$f"
done
ln -sf "$R/etc/hotplug.d/usb/99-dzawrt-wwan" \
  "$R/etc/hotplug.d/usbmisc/99-dzawrt-wwan"
ln -sf "$R/etc/hotplug.d/usb/99-dzawrt-wwan" \
  "$R/etc/hotplug.d/net/99-dzawrt-wwan"
ln -sf ../init.d/dzawrt-wwan-autofix \
  "$R/etc/rc.d/S99dzawrt-wwan-autofix"
touch "$R/etc/sysupgrade.conf"
for f in /usr/sbin/dzawrt-wwan-usbmode /usr/sbin/dzawrt-wwan-autofix \
         /usr/sbin/dzawrt-wwan-tool /etc/init.d/dzawrt-wwan-autofix \
         /etc/hotplug.d/usb/99-dzawrt-wwan \
         /etc/hotplug.d/usbmisc/99-dzawrt-wwan \
         /etc/hotplug.d/net/99-dzawrt-wwan \
         /etc/rc.d/S99dzawrt-wwan-autofix; do
  grep -qxF "$f" "$R/etc/sysupgrade.conf" 2>/dev/null || \
    echo "$f" >> "$R/etc/sysupgrade.conf"
done
[ -x "$R/usr/sbin/dzawrt-wwan-usbmode" ] && \
  "$R/usr/sbin/dzawrt-wwan-usbmode" "$R/etc/usb-mode.json" >/dev/null 2>&1
exit 0
