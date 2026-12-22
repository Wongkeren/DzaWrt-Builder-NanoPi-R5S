#!/bin/sh
# Pasang wwand tertanam offline saat boot pertama (cabang 25, .apk).
LOG=/root/wwand-install.log
if ls /root/wwand-packages/*.apk >/dev/null 2>&1; then
  timeout 600 apk add --allow-untrusted /root/wwand-packages/*.apk </dev/null >>"$LOG" 2>&1 && \
    /etc/init.d/wwand enable </dev/null >>"$LOG" 2>&1 && /etc/init.d/wwand start >>"$LOG" 2>&1
fi
exit 0
