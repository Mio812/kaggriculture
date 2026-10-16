#!/bin/bash
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis
for o in s1009:$D/ext_tetsutani_step1009_0927.py v4:$D/ext_s1009_hid_L87.py; do on=${o%%:*}; of=${o#*:}
  OPP=$of OUT=$A/h47smoke_$on NAME=h47smoke_$on GRID_SEED=924 SEED0=4000001 K=2 NPROC=2 RESUME=1 LIMIT=2 $PY intent/record_live_pool.py $V/sub_vT7h47_tet.py > /dev/null 2>&1
done
$PY - <<'PYEOF'
import json, glob
for d in ('h47smoke_s1009', 'h47smoke_v4'):
    for f in sorted(glob.glob('/mnt/d/kaggle/data/analysis/%s/*.json' % d)):
        r = json.load(open(f)); print(d, r['seed'], '钱差 %+.0f' % (r['opp_bank'] - r['bank']), '| look', r.get('our_look'), '| sh', r.get('our_sh'), '| sh2', r.get('our_sh2'), '| mlock', [(x['step'], x['act'], x.get('lead')) for x in r.get('our_mlock') or []][:1])
PYEOF
