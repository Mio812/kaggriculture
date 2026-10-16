#!/bin/bash
# 等第一夜结束(进程消失或 log 满 1920 行), 刷新注入个体 N1 为第一夜终最优, 然后启动第二夜。
cd /mnt/d/kaggle/kaggriculture/plansearch
export PYTHONIOENCODING=utf-8
while pgrep -f 'cma_driver.py --g[o]' >/dev/null; do n=$(wc -l < log_night1.jsonl); [ "$n" -ge 1920 ] && break; sleep 60; done
sleep 30
/home/mio/lz/bin/python - <<'PY'
import json
rows=[json.loads(l) for l in open('log_night1.jsonl')]; best=max(rows,key=lambda r:r['F'])
inj=json.load(open('inject_night2.json'))
items=inj['individuals'] if isinstance(inj,dict) and 'individuals' in inj else inj
for it in items:
    if isinstance(it,dict) and it.get('name')=='N1': it['knobs']=best['knobs']; it['_n1_source']='night1 final best g%d.i%d F=%+.0f'%(best['gen'],best['i'],best['F'])
json.dump(inj,open('inject_night2.json','w'),indent=1)
print('N1 refreshed to g%d.i%d F %+.0f (R1 %+.0f R2 %+.0f)'%(best['gen'],best['i'],best['F'],best['R1'],best['R2']))
PY
DIMS=cap_cow,cap_sheep,herd_shop_k,opp_herd_k,cap_goose,goose_shop_mode,herd_scale,straw_cap,straw_start,straw_full_day,melon_cap,melon_wave2,melon_wave2_day,melon_wave3,wheat_cap,tomato_n,hands_late,hands_early,land_day1,land_day2,sell_every,wheat_bulk_px,wheat_bulk_days,feed_buf_k
/home/mio/lz/bin/python cma_driver.py --go --dims $DIMS --inject inject_night2.json --w1 0.25 --w2 0.75 --opps v48_agent.py,v_ik.py --tapes --pop 24 --gens 100 --sigma 0.25 --seed 20260907 --procs 12 --rotate 0 --log /mnt/d/kaggle/kaggriculture/plansearch/log_night2.jsonl > /mnt/d/kaggle/kaggriculture/plansearch/run_night2.out 2>&1
tail -3 /mnt/d/kaggle/kaggriculture/plansearch/run_night2.out
