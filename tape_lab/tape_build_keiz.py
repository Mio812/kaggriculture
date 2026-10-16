# -*- coding: utf-8 -*-
"""tape_build_keiz.py — 把 6 局已缓存的 keiz 天梯回放做成「对手录带」, 口径与 tape_build.py 完全一致,
写到独立子群目录 ladder_opp_tapes_top/(不碰 ladder_opp_tapes/ 与 ladder_opp_tapes_new/)。

与 tape_build.py 的唯一差别: 这 6 局里我方(MioValentine)不在场(keiz vs Crop Dusta),
所以 (a) 录带席 = 名字含 'keiz' 的那一席, 由 TeamNames 自动认;
     (b) sim_to_r5 / first_div 不能取「同局内我方动作」, 改为 —— 与字段名同义的重建 ——
         在同一 seed 上让 v_r5s4pkg 坐 keiz 的对席、keiz 录带坐 keiz 原席, 跑满 719 步,
         逐步比 keiz 动作 == r5s4 动作。 语义 = 「这条带和 r5s4 面对它时会做的事有多像」。

验收 = 把双方录下来的动作流原样喂 kagsim, 终局钱必须与回放 rewards 逐元相同(位精确)。
只读回放, 只写新目录。 0 API 调用。
"""
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim  # noqa: E402
import grand_arena as GA  # noqa: E402

STEPS = 719
SRC = '/mnt/d/kaggle/data/live_gold'
OUT = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_top'
DEV = '/home/mio/kaggriculture/dev'
R5S4 = os.path.join(DEV, 'v_r5s4pkg.py')
EPS = ['105458810', '105475520', '105462264', '105451841', '105475530', '105468610']


def h100_of(tape):
    return hashlib.sha1(json.dumps(tape[:100], sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]


def tape_seat(rep):
    names = (rep.get('info') or {}).get('TeamNames') or []
    hit = [i for i, n in enumerate(names) if 'keiz' in str(n).lower()]
    return hit[0] if len(hit) == 1 else None


def build(ep):
    with open(os.path.join(SRC, ep + '.json')) as f:
        rep = json.load(f)
    info = rep.get('info') or {}
    steps = rep['steps']
    assert len(steps) == STEPS + 1, 'steps=%d' % len(steps)
    op = tape_seat(rep)
    assert op is not None, 'keiz seat not found: %r' % (info.get('TeamNames'),)
    me = 1 - op
    a_op = [steps[t][op].get('action') for t in range(1, STEPS + 1)]
    a_me = [steps[t][me].get('action') for t in range(1, STEPS + 1)]
    assert not any(a is None for a in a_op + a_me), 'None action'
    d = {
        'ep': str(info.get('EpisodeId') or ep),
        'seed': int(info['seed']),
        'name': (info.get('TeamNames') or [None, None])[op],
        'h100': h100_of(a_op),
        'sim_to_r5': None,   # 稍后填
        'first_div': None,   # 稍后填
        'tape': a_op,
    }
    meta = {'tape_seat': op, 'co_seat': me, 'co_name': (info.get('TeamNames') or [None, None])[me],
            'rewards': [float(x) for x in (rep.get('rewards') or [])], 'a_co': a_me,
            'statuses': rep.get('statuses')}
    return d, meta


def replay_check(seed, a0, a1):
    g = kagsim.Game(int(seed))
    for t in range(STEPS):
        g.step(a0[t], a1[t])
    f = g.observe(0)['farms']
    return float(f[0]['money']), float(f[1]['money'])


def sim_vs_r5s4(d, meta):
    """v_r5s4pkg 坐对席, keiz 录带坐原席, 同 seed 跑 719 步; 返回 (相同步比例, 第一处不同, 我方钱, 带方钱)。"""
    a = GA.load_agent(R5S4, 'r5')
    ts, cs = meta['tape_seat'], meta['co_seat']
    g = kagsim.Game(int(d['seed']))
    same = 0
    fd = STEPS
    for t in range(STEPS):
        mine = a.agent(g.observe(cs))
        theirs = d['tape'][t]
        if mine == theirs:
            same += 1
        elif fd == STEPS:
            fd = t
        if cs == 0:
            g.step(mine, theirs)
        else:
            g.step(theirs, mine)
    money = g.observe(0)['farms']
    return same / float(STEPS), fd, float(money[cs]['money']), float(money[ts]['money'])


def main():
    dry = '--dry-run' in sys.argv
    if not dry:
        os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    nok = 0
    rows = []
    for ep in EPS:
        d, meta = build(ep)
        ts, cs = meta['tape_seat'], meta['co_seat']
        a0 = d['tape'] if ts == 0 else meta['a_co']
        a1 = meta['a_co'] if ts == 0 else d['tape']
        m0, m1 = replay_check(d['seed'], a0, a1)
        rec = meta['rewards']
        exact = abs(m0 - rec[0]) < 1e-6 and abs(m1 - rec[1]) < 1e-6
        s, fd, r5_money, tape_money = sim_vs_r5s4(d, meta)
        d['sim_to_r5'] = s
        d['first_div'] = fd
        nok += int(exact)
        fp = os.path.join(OUT, '%s_%s.json' % (d['ep'], d['h100'][:6]))
        if exact and not dry:
            with open(fp, 'w') as f:
                json.dump(d, f)
        rows.append(dict(ep=d['ep'], seed=d['seed'], name=d['name'], h100=d['h100'], seat=ts,
                         co=meta['co_name'], sim=s, fd=fd, exact=exact,
                         sim0=m0, sim1=m1, rec0=rec[0], rec1=rec[1],
                         tape_rec=rec[ts], co_rec=rec[cs],
                         r5_money=r5_money, tape_vs_r5=tape_money,
                         file=os.path.basename(fp), size=os.path.getsize(fp) if os.path.exists(fp) else 0))
    print('== 6 条 keiz 带 (写到 %s%s) ==' % (OUT, ' [DRY]' if dry else ''))
    print('%-11s %-5s %4s %12s %8s %8s %7s %5s %10s' % (
        'ep', 'name', 'seat', 'seed', 'h100_6', 'replay', 'sim_r5', 'fdiv', 'file'))
    for r in rows:
        print('%-11s %-5s %4d %12d %8s %8s %7.4f %5d  %s (%.1f KB)' % (
            r['ep'], r['name'], r['seat'], r['seed'], r['h100'][:6],
            'EXACT' if r['exact'] else 'MISMATCH', r['sim'], r['fd'], r['file'], r['size'] / 1024.0))
        print('    验收: sim seat0/1 = %.2f/%.2f  vs 回放 rewards %.2f/%.2f   (带方=%s 席%d, 对手=%s)' % (
            r['sim0'], r['sim1'], r['rec0'], r['rec1'], r['name'], r['seat'], r['co']))
        print('    参考(算 sim_to_r5 那局): r5s4 $%.0f  vs  keiz带 $%.0f   |  原回放里 keiz $%.0f vs %s $%.0f' % (
            r['r5_money'], r['tape_vs_r5'], r['tape_rec'], r['co'], r['co_rec']))
    print('位精确验收: %d / %d   (%.1fs)' % (nok, len(EPS), time.time() - t0))
    with open('/mnt/d/kaggle/kaggriculture/tape_lab/keiz_tapes_meta.json', 'w') as f:
        json.dump(rows, f, indent=1)


if __name__ == '__main__':
    main()
