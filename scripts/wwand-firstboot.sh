#!/bin/sh
# Pasang wwand tertanam offline saat boot pertama (cabang 25, .apk).
LOG=/root/wwand-install.log
if ls /root/wwand-packages/*.apk >/dev/null 2>&1; then
  apk add --allow-untrusted /root/wwand-packages/*.apk >>"$LOG" 2>&1 && \
    /etc/init.d/wwand enable >>"$LOG" 2>&1 && /etc/init.d/wwand start >>"$LOG" 2>&1
fi
exit 0
