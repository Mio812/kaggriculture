# 天梯对手 → 本地磁带(分析流水线第 4 步): python ladder_to_tapes.py SUB [--min-score 1000] [--losses-only]
# 从 /mnt/d/kaggle/data/ladder_SUB/*.json 取对手席动作流, 写 dev/oppLAD_<sub>_<ep>_s<score>_<k>k.py(vIM 模板), 并把「输局或对手 ≥min-score」的磁带追加进 pool_ladder.json
# 用途: 让配对尺子的对手集包含我们实际输给的人(PG_OPPS=... 传入)
import sys, os, json, re, gzip, base64, glob
SUB = sys.argv[1]; MIN = int(sys.argv[sys.argv.index('--min-score') + 1]) if '--min-score' in sys.argv else 1000
LOSS_ONLY = '--losses-only' in sys.argv
DEV = '/home/mio/kaggriculture/dev'; LAD = '/mnt/d/kaggle/data/ladder_%s' % SUB
rows = {int(r['ep']): r for r in json.load(open(LAD + '/rows.json'))} if os.path.exists(LAD + '/rows.json') else {}
tpl = open(DEV + '/vIM.py').read()
m = re.search(r'base64.b64decode\(\n"([^"]+)"', tpl)
built = []
for fp in sorted(glob.glob(LAD + '/*.json')):
    ep = os.path.basename(fp).split('.')[0]
    if not ep.isdigit(): continue
    r = rows.get(int(ep), {})
    lost = (r.get('my_reward') or 0) < (r.get('opp_reward') or 0)
    sc = r.get('opp_score') or 0
    if LOSS_ONLY and not lost: continue
    if not lost and sc < MIN: continue
    rep = json.load(open(fp))
    names = rep['info'].get('TeamNames'); names = eval(names) if isinstance(names, str) else names
    me = names.index('MioValentine') if 'MioValentine' in names else 0; opp = 1 - me
    tape = []
    for si in range(1, len(rep['steps'])):   # 偏移 +1: steps[t].action 是状态 t-1 上的动作
        a = rep['steps'][si][opp].get('action')
        tape.append([a.get('farmer') or ['PASS'], list(a.get('hands') or []), list(a.get('market') or [])] if isinstance(a, dict) else [['PASS'], [], []])
    b64 = base64.b64encode(gzip.compress(json.dumps(tape, separators=(',', ':')).encode(), 9)).decode()
    nm = 'oppLAD_%s_%s_s%d_%dk' % (SUB, ep, int(sc), int(r.get('opp_reward') or 0) // 1000)
    open(DEV + '/%s.py' % nm, 'w').write(tpl.replace(m.group(1), b64))
    built.append(nm)
    print('built', nm, '(输局)' if lost else '')
pool_f = '/mnt/d/kaggle/data/opp_live/pool_ladder.json'
pool = json.load(open(pool_f)) if os.path.exists(pool_f) else []
for nm in built:
    if nm not in pool: pool.append(nm)
json.dump(pool, open(pool_f, 'w')); print('pool_ladder.json:', len(pool))
