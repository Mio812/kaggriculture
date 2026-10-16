import sys
sys.path.insert(0, '.')
import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)

CANDS = ['v_koushik.py', 'v_joce.py']
OPPS = ['v_eco.py', 'vN12q.py']
SEEDS = [2510000, 2520000]

rows = []
for cand in CANDS:
    for opp in OPPS:
        for seed in SEEDS:
            for seat in (0, 1):
                try:
                    me, op = GA.play(GA.DEV + '/' + cand, GA.DEV + '/' + opp, seed, seat)
                    result = 'WIN' if me > op else ('LOSS' if me < op else 'TIE')
                    rows.append((cand, opp, seed, seat, me, op, me - op, result, ''))
                except Exception as e:
                    rows.append((cand, opp, seed, seat, None, None, None, 'ERROR', str(e)[:120]))

print(f"{'cand':<14}{'opp':<12}{'seed':<10}{'seat':<6}{'me':>10}{'op':>10}{'diff':>10}  result  note")
for r in rows:
    cand, opp, seed, seat, me, op, diff, result, note = r
    me_s = f"{me:,.0f}" if me is not None else "  n/a"
    op_s = f"{op:,.0f}" if op is not None else "  n/a"
    diff_s = f"{diff:,.0f}" if diff is not None else "  n/a"
    print(f"{cand:<14}{opp:<12}{seed:<10}{seat:<6}{me_s:>10}{op_s:>10}{diff_s:>10}  {result:<6}  {note}")

print()
print("=== per (cand,opp) summary ===")
from collections import defaultdict
agg = defaultdict(lambda: {'W':0,'L':0,'T':0,'me_sum':0.0,'op_sum':0.0,'n':0,'err':0})
for cand, opp, seed, seat, me, op, diff, result, note in rows:
    k = (cand, opp)
    if result == 'ERROR':
        agg[k]['err'] += 1
        continue
    agg[k]['n'] += 1
    agg[k]['me_sum'] += me
    agg[k]['op_sum'] += op
    if result == 'WIN': agg[k]['W'] += 1
    elif result == 'LOSS': agg[k]['L'] += 1
    else: agg[k]['T'] += 1
for k, v in agg.items():
    n = max(1, v['n'])
    print(f"{k[0]:<14}{k[1]:<12} W-L-T={v['W']}-{v['L']}-{v['T']}  mean_me={v['me_sum']/n:,.0f}  mean_op={v['op_sum']/n:,.0f}  errors={v['err']}")
