# 金池锦标赛: 从 gold_manifest 取 rating 最高的可用席位 -> 建磁带 -> 打现任冠军
# 用法: python gold_tourney.py [N=4]  (在 /home/mio/kaggriculture/dev 跑)
import csv, json, gzip, base64, re, os, sys, subprocess

POOL = '/mnt/d/kaggle/data/gold_pool'
DEV = '/home/mio/kaggriculture/dev'
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4
CHAMP = sys.argv[2] if len(sys.argv) > 2 else 'vG_gold_rian134.py'

rows = [r for r in csv.DictReader(open(POOL + '/gold_manifest.csv'))
        if r['tape_cand'] == '1' and os.path.exists(POOL + '/replays/%s.json' % r['episode_id'])]
rows.sort(key=lambda r: -float(r['rating']))
tpl = open(DEV + '/vIM.py').read()
m = re.search(r'base64.b64decode\(\n\"([^\"]+)\"', tpl)
built = []
seen_team = set()
for r in rows:
    if len(built) >= N: break
    if r['team'] in seen_team: continue   # 每队只取最高分一席
    seen_team.add(r['team'])
    rep = json.load(open(POOL + '/replays/%s.json' % r['episode_id']))
    ti = int(r['seat'])
    tape = []
    for st in rep['steps'][1:]:   # 跳过 steps[0]: 回放里 action 是【产生】该观测的动作(0910 逐字节验证 40/40)
        a = st[ti].get('action')
        if not isinstance(a, dict):
            tape.append([['PASS'], [], []]); continue
        tape.append([a.get('farmer') or ['PASS'], list(a.get('hands') or []), list(a.get('market') or [])])
    b64 = base64.b64encode(gzip.compress(json.dumps(tape, separators=(',', ':')).encode(), 9)).decode()
    name = 'vP_r%s_b%sk_e%s' % (r['rating'], int(float(r['bank']) // 1000), r['episode_id'][-4:])
    open(DEV + '/%s.py' % name, 'w').write(tpl.replace(m.group(1), b64))
    built.append(name)
    print('built %s (team%s %s)' % (name, r['team'], r['date']), flush=True)

for name in built:
    out = subprocess.run(['/home/mio/lz/bin/python', 'arena.py', name + '.py', CHAMP, '8', '1080000'],
                         cwd=DEV, capture_output=True, text=True)
    tail = [l for l in out.stdout.splitlines() if l.startswith('===')]
    print(tail[-1] if tail else 'ARENA FAIL: ' + out.stderr[-200:], flush=True)
