#!/bin/bash
# thin wrapper so PowerShell never has to quote JSON
cd /mnt/d/kaggle/kaggriculture/timing_lab
PY=/home/mio/lz/bin/python
case "$1" in
  smoke_parent) $PY smoke.py '{"hold_sell": ""}' vN22a.py ;;
  smoke_v1)     $PY smoke.py '{"hold_sell": "STRAWBERRY:17,TOMATO:21,EGG:21"}' vN26a.py ;;
  smoke_v3)     $PY smoke.py '{"hold_sell": "STRAWBERRY:17"}' vN26a.py ;;
  smoke_v1m0)   $PY smoke.py '{"hold_sell": "STRAWBERRY:17,TOMATO:21,EGG:21", "hold_drop_mode": 0}' vN26a.py ;;
  ab)           shift; $PY timing_ab.py "$@" ;;
  *)            $PY "$@" ;;
esac
