#!/system/bin/sh
# K100 dual boot: after Android has booted from slot b, make slot a (the boot
# menu in boot_a) active again, so the next power-on or reboot shows the
# iOS / Android menu instead of going straight back to Android.
# Code 9 is IBootControl.setActiveBootSlot, code 1 getActiveBootSlot.
MODDIR=${0%/*}
LOG=$MODDIR/last.log
S=android.hardware.boot.IBootControl/default
until [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 2; done
sleep 10
{
  date
  if [ "$(getprop ro.boot.slot_suffix)" != _b ]; then
    echo "running from slot $(getprop ro.boot.slot_suffix), nothing to do"
  else
    service call "$S" 9 i32 0
    echo "active slot after the call (0 = a):"
    service call "$S" 1
  fi
} > "$LOG" 2>&1
