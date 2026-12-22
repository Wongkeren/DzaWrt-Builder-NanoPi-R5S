#!/bin/sh
# DzaWrt - aktifkan auto-fix ModemManager tertanam (idempotent, boot pertama).
R="${DZAWRT_ROOT:-}"
mkdir -p "$R/root/.dzawrt-files/modemmanager" "$R/etc/hotplug.d/usbmisc" \
  "$R/etc/hotplug.d/net" "$R/etc/rc.d"
for f in usr/sbin/dzawrt-mm-autofix usr/sbin/dzawrt-mm-usbmode \
         etc/init.d/dzawrt-mm-autofix etc/hotplug.d/usb/99-dzawrt-mm; do
  [ -f "$R/$f" ] && chmod 755 "$R/$f"
done
ln -sf "$R/etc/hotplug.d/usb/99-dzawrt-mm" \
  "$R/etc/hotplug.d/usbmisc/99-dzawrt-mm"
ln -sf "$R/etc/hotplug.d/usb/99-dzawrt-mm" \
  "$R/etc/hotplug.d/net/99-dzawrt-mm"
ln -sf ../init.d/dzawrt-mm-autofix \
  "$R/etc/rc.d/S99dzawrt-mm-autofix"
touch "$R/etc/sysupgrade.conf"
for f in /usr/sbin/dzawrt-mm-usbmode /usr/sbin/dzawrt-mm-autofix \
         /etc/init.d/dzawrt-mm-autofix \
         /etc/hotplug.d/usb/99-dzawrt-mm \
         /etc/hotplug.d/usbmisc/99-dzawrt-mm \
         /etc/hotplug.d/net/99-dzawrt-mm \
         /etc/rc.d/S99dzawrt-mm-autofix; do
  grep -qxF "$f" "$R/etc/sysupgrade.conf" 2>/dev/null || \
    echo "$f" >> "$R/etc/sysupgrade.conf"
done
[ -x "$R/usr/sbin/dzawrt-mm-usbmode" ] && \
  "$R/usr/sbin/dzawrt-mm-usbmode" "$R/etc/usb-mode.json" >/dev/null 2>&1
exit 0
