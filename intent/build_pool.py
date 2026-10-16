# -*- coding: utf-8 -*-
# 批量建对手池 —— USER 0910:「我们有每日大量的数据,是你把对手池做少了,泛化能力太弱了」。
#
# 清点(建池前):金池回放在盘 1,550 局 · ep0830 664 局 · 8 月 parquet 67,194 局索引
#             而实际做成录带的只有 **63 条 / 56 个 agent**。
# 后果(今天全部量到过):
#   · 泛化缺口 vN22c 调参池 60.3% vs 干净池 30.4%
#   · r5 异常:K 折主池只比 vN22c 高 2.6pp,天梯高 1,014 分 —— 疑因主池大半是 r5 家族(相关 0.974-0.998)
#   · 本地测得好的改动上天梯常不兑现
#
# 建池规则:
#   ① 一条录带 = (某局某席位的 719 步动作流 + 该局的 seed) —— 用它自己的 seed 重放, 城/店在语境内
#   ② 每支队最多 N 条(默认 2), 保对手多样性而不是局数
#   ③ 记录 rating / bank / 是否胜 / 开店前缀 —— 供之后按段位与店况分层
#   ④ ⛔ 与既有池(ourband / new / 干净留出集)去重, 不污染留出集
import os, sys, json, glob, csv, collections, time

G = '/mnt/d/kaggle/data/gold_pool'
AN = '/mnt/d/kaggle/data/analysis'
OUT = AN + '/ladder_opp_tapes_mass'


def _mk(args):
    ep, seat, team, rating, bank, opp_bank = args
    f = os.path.join(G, 'replays', '%s.json' % ep)
    if not os.path.exists(f):
        return None
    try:
        d = json.load(open(f))
    except Exception:
        return None
    st = d.get('steps') or []
    if len(st) < 720:
        return None
    seed = ((d.get('info') or {}).get('seed')
            or (d.get('configuration') or {}).get('seed'))
    if seed is None:
        return None
    tape = []
    for t in range(719):
        try:
            a = st[t + 1][seat].get('action')   # 回放里 action 是【产生】该观测的动作 => 整体前移一步(0910 逐字节验证 40/40)
        except Exception:
            return None
        if not isinstance(a, dict):
            return None
        tape.append({'farmer': a.get('farmer') or ['PASS'],
                     'hands': list(a.get('hands') or []),
                     'market': list(a.get('market') or [])})
    nm = (d.get('info') or {}).get('TeamNames') or []
    name = nm[seat] if seat < len(nm) else ('team%s' % team)
    fn = '%s_%s.json' % (ep, ('%08x' % (abs(hash(name)) & 0xffffffff))[:6])
    json.dump({'ep': ep, 'seed': int(seed), 'name': name, 'seat': seat,
               'rating': rating, 'bank': bank, 'opp_bank': opp_bank,
               'won': 1 if bank > opp_bank else 0, 'tape': tape},
              open(os.path.join(OUT, fn), 'w'))
    return fn, name, rating, bank


if __name__ == '__main__':
    from multiprocessing import Pool
    PER_TEAM = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()

    # 既有池的 episode, 避免重复与留出集污染
    used_ep = set()
    for d in glob.glob(AN + '/ladder_opp_tapes*'):
        if d.endswith('_mass'): continue
        for f in glob.glob(d + '/*.json'):
            used_ep.add(os.path.basename(f).split('_')[0])
    print('既有池 episode %d 个(将跳过)' % len(used_ep), flush=True)

    rows = list(csv.DictReader(open(os.path.join(G, 'gold_manifest.csv'))))
    per = collections.Counter()
    pick = []
    # 按 rating 降序, 保证质量; 每队限额保多样性
    cand = []
    for r in rows:
        try:
            if int(r.get('replay', 0)) != 1: continue
            if r['episode_id'] in used_ep: continue
            cand.append((int(r['rating']), r['episode_id'], int(r['seat']),
                         r['team'], float(r['bank'])))
        except Exception:
            continue
    cand.sort(key=lambda x: -x[0])
    seen_ep_seat = set()
    for rating, ep, seat, team, bank in cand:
        if per[team] >= PER_TEAM: continue
        if (ep, seat) in seen_ep_seat: continue
        seen_ep_seat.add((ep, seat)); per[team] += 1
        pick.append((ep, seat, team, rating, bank, 0.0))
        if len(pick) >= LIMIT: break
    print('候选 %d 局(在盘 · 未入既有池 · 每队≤%d),rating %d~%d'
          % (len(pick), PER_TEAM, pick[-1][3], pick[0][3]), flush=True)

    P = Pool(12, maxtasksperchild=1)
    made = [x for x in P.map(_mk, pick) if x]
    P.close(); P.join()
    names = collections.Counter(x[1] for x in made)
    rt = sorted(x[2] for x in made)
    print()
    print('=> 建成 %d 条录带 / %d 个不同对手  [%.0fs]' % (len(made), len(names), time.time() - t0))
    if rt:
        print('   rating 分布: min %d  p25 %d  中位 %d  p75 %d  max %d'
              % (rt[0], rt[len(rt) // 4], rt[len(rt) // 2], rt[3 * len(rt) // 4], rt[-1]))
    print('   落地目录: %s' % OUT)
    print()
    print('   与既有池合计: %d 个对手'
          % (len(names) + len(set(json.load(open(f)).get('name')
                                  for d in glob.glob(AN + '/ladder_opp_tapes*')
                                  if not d.endswith('_mass')
                                  for f in glob.glob(d + '/*.json')))))
