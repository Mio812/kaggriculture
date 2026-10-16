# 实时金牌区管线: 榜前队 -> 现役submission -> 今日对局 -> CDN回放(带UA) -> 磁带 -> 状态全放D:
import requests, json, gzip, base64, re, csv, os, time, sys

RAW = '/home/mio/kaggriculture/ep0901'
DEV = '/home/mio/kaggriculture/dev'
OUT = '/mnt/d/kaggle/data/live_gold'
os.makedirs(OUT, exist_ok=True)
TOP = {16714457: 'CropDusta', 16723620: 'JungHoon3', 16729212: 'lilishyxf', 16622898: 'sbolball', 16651244: 'KnightFavonius',
       16623608: 'DmitryLarko', 16674508: 'GiulioRavasio', 16654266: 'team16654266', 16624921: 'skymachine', 16795062: 'SatoshiNguyen',
       16727103: 'sword3522', 16655098: 'BrotronCarbide', 16671767: 'Kaileh57', 16623716: 'tetsuya', 16662883: 'OceanMix'}   # 0904 榜前 13 + 旧两队
MAXDL = int(sys.argv[2]) if len(sys.argv) > 2 else 4
TODAY = sys.argv[1] if len(sys.argv) > 1 else '2026-09-01'

latest = {}
for r in csv.DictReader(open(RAW + '/episodes.csv')):
    for s in (0, 1):
        tm = int(r['team_%d' % s] or 0)
        if tm in TOP and (tm not in latest or r['create_time'] > latest[tm][1]):
            latest[tm] = (int(r['sub_%d' % s]), r['create_time'])
ses = requests.Session()
ses.headers.update({'User-Agent': 'Mozilla/5.0', 'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + open(os.path.expanduser('~/.kaggle/access_token')).read().strip()})
fresh = []
for tm, (sub, _) in latest.items():
    r = ses.post('https://www.kaggle.com/api/i/competitions.EpisodeService/ListEpisodes',
                 json={'submissionId': sub}, timeout=30)
    if r.status_code != 200:
        print(TOP[tm], 'ListEpisodes HTTP', r.status_code); continue
    for ep in r.json().get('episodes', []):
        if (ep.get('endTime') or '') >= TODAY:
            for a in ep.get('agents', []):
                if a.get('submissionId') == sub and (a.get('reward') or 0) > 60000 and all((ag.get('updatedScore') or 0) >= 1600 for ag in ep.get('agents', [])):
                    fresh.append((a['reward'], int(ep['id']), TOP[tm], ep))
    time.sleep(1)
fresh.sort(reverse=True)
print('今日金区席位:', len(fresh))
tpl = open(DEV + '/vIM.py').read()
m = re.search(r'base64.b64decode\(\n\"([^\"]+)\"', tpl)
built, seen = [], set()
for rw, eid, name, epinfo in fresh:
    if len(built) >= MAXDL: continue
    fp = OUT + '/%d.json' % eid
    if not os.path.exists(fp):
        r = ses.get('https://www.kaggleusercontent.com/episodes/%d.json' % eid, timeout=120)
        if r.status_code != 200 or len(r.content) < 100000:
            print('回放失败', eid, r.status_code, len(r.content)); continue
        open(fp, "wb").write(r.content)
        time.sleep(2)
    rep = json.load(open(fp))
    rws = rep.get('rewards') or [0, 0]
    # 金池清单登记(供 gold_filter.py 过闸): 两席 rating=updatedScore, bank=reward
    MAN = '/mnt/d/kaggle/data/gold_pool/gold_manifest.csv'
    seen_eps = {r2['episode_id'] for r2 in csv.DictReader(open(MAN))} if os.path.exists(MAN) else set()
    if str(eid) not in seen_eps:
        with open(MAN, 'a', newline='') as fh:
            w = csv.writer(fh)
            for si_, ag in enumerate(epinfo.get('agents', [])[:2]):
                sc_ = float(ag.get('updatedScore') or 0); rw_ = float(ag.get('reward') or 0)
                w.writerow([eid, (epinfo.get('endTime') or '')[:10], si_, ag.get('teamId'), int(sc_), int(rw_), int(sc_ >= 2000), 1])
    ti = 0 if abs((rws[0] or 0) - rw) < 1 else 1
    tape = []
    for st in rep['steps']:
        a = st[ti].get('action')
        if not isinstance(a, dict):
            tape.append([['PASS'], [], []]); continue
        tape.append([a.get('farmer') or ['PASS'], list(a.get('hands') or []), list(a.get('market') or [])])
    b64 = base64.b64encode(gzip.compress(json.dumps(tape, separators=(',', ':')).encode(), 9)).decode()
    nm = 'vLIVE_%s_%dk' % (name, int(rw) // 1000)
    path = DEV + '/%s.py' % nm
    open(path, 'w').write(tpl.replace(m.group(1), b64))
    assert os.path.getsize(path) > 8000, nm
    built.append(nm); seen.add(name)
    print('built', nm, 'ep', eid, 'size', os.path.getsize(path))
print('BUILT:', built)
open(OUT + '/built.json', 'w').write(json.dumps(built))
