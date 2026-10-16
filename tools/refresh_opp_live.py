# 活体对手池刷新: 用我方天梯对局的真实对手(当前分布!)重建磁带池, 治仪器过时病
# 来源 = 我方 sub 最近 N 局的对面席位; 输出 dev/oppLIVE_*.py + 池清单
import requests, json, gzip, base64, re, time, os, sys

DEV = '/home/mio/kaggriculture/dev'
OUT = '/mnt/d/kaggle/data/opp_live'
os.makedirs(OUT, exist_ok=True)
MY_SUBS = [55959063, 55942387]   # 0902: 新现役 vN10c + iulian 带(kenjo 带已轮出)
N_PER = int(sys.argv[1]) if len(sys.argv) > 1 else 8
ses = requests.Session()
ses.headers.update({'User-Agent': 'Mozilla/5.0', 'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + open(os.path.expanduser('~/.kaggle/access_token')).read().strip()})
cands = []
for sub in MY_SUBS:
    r = ses.post('https://www.kaggle.com/api/i/competitions.EpisodeService/ListEpisodes',
                 json={'submissionId': sub}, timeout=30)
    time.sleep(1.2)
    if r.status_code != 200: continue
    for ep in sorted(r.json().get('episodes', []), key=lambda e: e.get('endTime', ''), reverse=True):
        for a in ep.get('agents', []):
            if a.get('submissionId') != sub and (a.get('reward') or 0) > 55000:
                cands.append(((a.get('updatedScore') or 0), a['reward'], int(ep['id']), a.get('submissionId')))
# 按对手分排序去重(同对手 sub 只取一局), 取分最高的 N_PER*2
cands.sort(reverse=True)
tpl = open(DEV + '/vIM.py').read()
m = re.search(r'base64.b64decode\(\n\"([^\"]+)\"', tpl)
seen_sub = set(); built = []
# 清掉旧活体池
for f in os.listdir(DEV):
    if f.startswith('oppLIVE_'): os.remove(os.path.join(DEV, f))
for sc, rw, eid, osub in cands:
    if osub in seen_sub or len(built) >= N_PER * 2: continue
    seen_sub.add(osub)
    fp = OUT + '/%d.json' % eid
    if not os.path.exists(fp):
        rr = ses.get('https://www.kaggleusercontent.com/episodes/%d.json' % eid, timeout=120)
        time.sleep(2)
        if rr.status_code != 200 or len(rr.content) < 100000: continue
        open(fp, 'wb').write(rr.content)
    rep = json.load(open(fp))
    rws = rep.get('rewards') or [0, 0]
    ti = 0 if abs((rws[0] or 0) - rw) < 1 else 1
    tape = []
    for st in rep['steps'][1:]:   # 跳过 steps[0]: 回放里 action 是【产生】该观测的动作(0910 逐字节验证 40/40)
        a = st[ti].get('action')
        tape.append([a.get('farmer') or ['PASS'], list(a.get('hands') or []), list(a.get('market') or [])] if isinstance(a, dict) else [['PASS'], [], []])
    b64 = base64.b64encode(gzip.compress(json.dumps(tape, separators=(',', ':')).encode(), 9)).decode()
    nm = 'oppLIVE_s%d_%dk' % (int(sc), int(rw) // 1000)
    path = DEV + '/%s.py' % nm
    open(path, 'w').write(tpl.replace(m.group(1), b64))
    if os.path.getsize(path) < 8000: os.remove(path); continue
    built.append(nm)
    print('built', nm, flush=True)
json.dump(built, open(OUT + '/pool.json', 'w'))
print('活体池:', len(built))
