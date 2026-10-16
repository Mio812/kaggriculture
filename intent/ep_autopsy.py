# -*- coding: utf-8 -*-
# 天梯对局解剖:逐日双方钱 + 市场价 + 双方卖单量/估计收入 + 我方路由器实际走的成员(前缀哈希匹配)+ 抽出对手录带(原生席位, steps[t+1] 对齐)入「我方天梯对手池」。
# 用法: python intent/ep_autopsy.py <replay.json> <my_reward> [router.json]
import os, sys, json, hashlib, collections
AN = '/mnt/d/kaggle/data/analysis'
OUTD = os.environ.get('OUTD', AN + '/ladder_opp_tapes_mine'); os.makedirs(OUTD, exist_ok=True)
ME_OUTD = os.environ.get('ME_OUTD')          # 也把「我方」席位的带落到这里(用于收某个提交自己的路线族)
rp, my_reward = sys.argv[1], float(sys.argv[2])
router = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
j = json.load(open(rp)); st = j['steps']; info = j.get('info') or {}
rew = j.get('rewards') or [None, None]
me = 0 if rew[0] is not None and abs(float(rew[0]) - my_reward) < 1 else 1
op = 1 - me
names = info.get('TeamNames') or [None, None]
seed = info.get('seed') or (j.get('configuration') or {}).get('seed')
print('ep %s seed %s | 我=席 %d(%s) 钱 %.0f | 对手=席 %d(%s) 钱 %.0f' % (j.get('id'), seed, me, names[me], rew[me], op, names[op], rew[op]))
KEY = ['WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'FERTILIZER', 'EGG', 'CARROT', 'TOMATO']


def prefix_hash(tape, n):
    h = hashlib.md5()
    for a in tape[:n]:
        ops = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        h.update(('|'.join(','.join(str(x) for x in (o or ['PASS'])) for o in ops)).encode())
        h.update(b';')
    return h.hexdigest()[:16]


tapes = {}
for seat in (0, 1):
    tape = []
    for i in range(719):
        a = st[i + 1][seat].get('action') or {}
        tape.append({'farmer': a.get('farmer') or ['PASS'], 'hands': list(a.get('hands') or []), 'market': list(a.get('market') or [])})
    tapes[seat] = tape
# 逐日表
shops = []
for t in range(0, 720, 24):
    sh = st[t][0]['observation']['town']['unlocked_shops']
    for s in sh[len(shops):]:
        shops.append((t // 24, s))
print('开店序列:', ' '.join('d%d:%s' % (d, s[:8]) for d, s in shops))
sell = {0: collections.defaultdict(lambda: collections.defaultdict(int)), 1: collections.defaultdict(lambda: collections.defaultdict(int))}
rev = {0: collections.defaultdict(lambda: collections.defaultdict(float)), 1: collections.defaultdict(lambda: collections.defaultdict(float))}
buy = {0: collections.defaultdict(lambda: collections.defaultdict(int)), 1: collections.defaultdict(lambda: collections.defaultdict(int))}
for i in range(719):
    price = st[i][0]['observation']['market']['prices']
    d = i // 24
    for seat in (0, 1):
        for m in tapes[seat][i]['market']:
            if not m:
                continue
            opn = m[0]; item = m[1] if len(m) > 1 else ''; q = int(m[2]) if len(m) > 2 and str(m[2]).lstrip('-').isdigit() else 1
            if opn.startswith('SELL'):
                sell[seat][d][item] += q; rev[seat][d][item] += q * float(price.get(item, 0))
            else:
                buy[seat][d][opn + ':' + item] += q
print('%3s %7s %7s | %s | 我卖(件) | 对手卖(件)' % ('day', '我钱', '对手钱', ' '.join('%4s' % k[:4] for k in KEY[:6])))
for d in range(30):
    t = d * 24
    o = st[t][0]['observation']; f = o['farms']; p = o['market']['prices']
    ms = ' '.join('%s%d' % (k[:2], v) for k, v in sorted(sell[me][d].items()) if v)
    os_ = ' '.join('%s%d' % (k[:2], v) for k, v in sorted(sell[op][d].items()) if v)
    print('%3d %7.0f %7.0f | %s | %s | %s' % (d, f[me]['money'], f[op]['money'], ' '.join('%4d' % p.get(k, 0) for k in KEY[:6]), ms[:34], os_[:34]))
tot = {s: collections.defaultdict(float) for s in (0, 1)}; cnt = {s: collections.defaultdict(int) for s in (0, 1)}
for s in (0, 1):
    for d in range(30):
        for k, v in rev[s][d].items():
            tot[s][k] += v
        for k, v in sell[s][d].items():
            cnt[s][k] += v
print('估计销售收入(按卖单时价×量):')
for k in KEY:
    print('   %-11s 我 %4d 件 $%7.0f | 对手 %4d 件 $%7.0f' % (k, cnt[me][k], tot[me][k], cnt[op][k], tot[op][k]))
bt = {s: collections.Counter() for s in (0, 1)}
for s in (0, 1):
    for d in range(30):
        for k, v in buy[s][d].items():
            bt[s][k] += v
print('我方买单合计:', dict(bt[me].most_common(8))); print('对手买单合计:', dict(bt[op].most_common(8)))
# 我方路由器实际走的成员
if router:
    M = router['members']
    for n in (144, 216, 288, 360, 719):
        h = prefix_hash(tapes[me], n)
        hit = [m['name'] for m in M if m['prefix'].get(str(n)) == h] if n != 719 else [m['name'] for m in M if prefix_hash(m['tape'], 719) == h]
        print('  我方前 %3d 步 = 成员 %s' % (n, (hit[:3] if hit else '无匹配(脱轨/非成员)')))
# 对手录带入池(原生席位)
EPID = (info.get('EpisodeId') or j.get('id'))
out = OUTD + '/%s_s%d.json' % (EPID, op)
money = [[st[t][0]['observation']['farms'][s]['money'] for t in range(0, 720, 24)] for s in (0, 1)]
json.dump({'ep': str(j.get('id')), 'seed': seed, 'name': names[op], 'seat': op, 'bank': rew[op], 'opp_bank': rew[me], 'won': 1 if rew[op] > rew[me] else 0,
           'day': str(st[-1][0].get('observation', {}).get('day')), 'shops': shops, 'money': money[op], 'tape': tapes[op], 'source': 'ladder_56121978'}, open(out, 'w'))
print('对手录带 →', out)
if ME_OUTD:
    os.makedirs(ME_OUTD, exist_ok=True)
    out2 = ME_OUTD + '/%s_s%d.json' % (EPID, me)
    json.dump({'ep': str(j.get('id')), 'seed': seed, 'name': names[me], 'seat': me, 'bank': rew[me], 'opp_bank': rew[op], 'won': 1 if rew[me] > rew[op] else 0,
               'day': str(st[-1][0].get('observation', {}).get('day')), 'shops': shops, 'money': money[me], 'tape': tapes[me], 'source': 'ladder_sub_tapes'}, open(out2, 'w'))
    print('我方录带 →', out2)
