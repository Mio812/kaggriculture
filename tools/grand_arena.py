# 大竞技场: PTCG 式全对手池终审仪器(USER 0908:「吸取ptcg全对手池策略,建立竞技场」)
# 全谱对手 x 双席 x 配对种子, kagsim 引擎(保真全等, 33x), 分层计权总分卡
# 用法: python grand_arena.py 候选.py [seeds_per=2] [seed0=1400000]
import os, sys, importlib.util, json, time
import kagsim

DEV = '/home/mio/kaggriculture/dev'
ROSTER = [
    # (文件, 层, 权重). USER 0902:「我们的模拟不是死对手吧, 对面也是要会操作的」⇒ 只给会反应的对手计权:
    # T1 = 反应式公开 bot(真 agent 代码, 按 obs 决策); T0 = 我方现任(自战); T2/T3 磁带 = 录像回放(死对手)只展示不计权
    ('v48_agent.py', 'T1', 3.0), ('pub_rayk_c92.py', 'T1', 3.0), ('pub_v21.py', 'T1', 2.0), ('pub_v20.py', 'T1', 2.0),
    ('v2900_rc5.py', 'T1', 1.5), ('pub_v27.py', 'T1', 1.0),
    ('vN10a.py', 'T0', 2.0),
    ('vPK_iulian_s2821_99k.py', 'T2', 0.0), ('vT_kenjo158.py', 'T2', 0.0),
    ('vPEAK_ocean_s2628_95k.py', 'T2', 0.0), ('vPK_xiluo_s2752_95k.py', 'T2', 0.0),
    ('vPK_zhyph_s2772_103k.py', 'T2', 0.0), ('vPK_dusta_s2878_106k.py', 'T2', 0.0),
    ('vIM.py', 'T2', 0.0), ('vG_gold_rian134.py', 'T2', 0.0),
    ('opp_B1_r1180_1615.py', 'T4', 0.0), ('opp_B2_r1503_7535.py', 'T4', 0.0),
]
# T3: 活体池最新 6 条(磁带, 只展示)
try:
    pool = json.load(open('/mnt/d/kaggle/data/opp_live/pool.json'))
    for nm in pool[:6]:
        ROSTER.append((nm + '.py', 'T3', 0.0))
except Exception:
    pass
CLONE = {'vPK_iulian_s2821_99k.py', 'vT_kenjo158.py', 'vPEAK_ocean_s2628_95k.py', 'vG_gold_rian134.py',
         'oppLIVE_s1391_103k.py', 'oppLIVE_s1385_135k.py', 'oppLIVE_s1339_149k.py', 'oppLIVE_s1258_96k.py'}
# 样本内块(搜索训练/验证用过) —— 在这些块上跑判决要打警告
INSAMPLE = {1400000, 1400037, 1400074, 1400111}

def load_agent(path, tag):
    spec = importlib.util.spec_from_file_location('ga_%s_%d' % (tag, int(time.time() * 1e6) % 10**9), path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def play(cand_path, opp_path, seed, cand_seat):
    # 每局新鲜加载(重置模块状态; v48 等有状态 agent 需要)
    a = load_agent(cand_path, 'c'); b = load_agent(opp_path, 'o')
    g = kagsim.Game(seed)
    for _ in range(720):
        if cand_seat == 0:
            g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
        else:
            g.step(b.agent(g.observe(0)), a.agent(g.observe(1)))
    me = g.observe(cand_seat)['farms'][cand_seat]['money']
    op = g.observe(1 - cand_seat)['farms'][1 - cand_seat]['money']
    return me, op

def main():
    cand = sys.argv[1]
    per = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    seed0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1500000
    if seed0 in INSAMPLE: print('⚠ 样本内块 %d(搜索训练/验证用过): 此分卡不能当判决, 判决块用 1500000/1600000/1700000' % seed0)
    cp = os.path.join(DEV, cand)
    assert os.path.exists(cp) and os.path.getsize(cp) > 4000, '候选文件缺失/过小'
    t0 = time.time()
    tiers = {}
    wsum = wtot = 0.0
    v48_line = None
    all_me, all_op, all_w = [], [], []
    for fn, tier, w in ROSTER:
        op = os.path.join(DEV, fn)
        if not os.path.exists(op): continue
        W = L = 0; ms = []; mes = []; ops_ = []
        for i in range(per):
            for seat in (0, 1):
                try:
                    me, o = play(cp, op, seed0 + i * 37, seat)
                except Exception as e:
                    print('  ⚠ %s 局异常: %s' % (fn, str(e)[:60])); continue
                if me > o: W += 1
                elif me < o: L += 1
                ms.append(me - o); mes.append(me); ops_.append(o)
        n = max(1, W + L)
        t = tiers.setdefault(tier, [0, 0, 0.0, 0])
        t[0] += W; t[1] += L; t[2] += sum(ms); t[3] += len(ms)
        wsum += w * W / n; wtot += w
        if w > 0:
            all_me += mes; all_op += ops_; all_w += [w] * len(ms)
        line = '%-28s %s w%.2f %2dW-%2dL 均差$%+8.0f  我$%6.0f 对$%6.0f' % (
            fn[:-3], tier, w, W, L, sum(ms) / max(1, len(ms)), sum(mes) / max(1, len(mes)), sum(ops_) / max(1, len(ops_)))
        print(line)
        if fn == 'v48_agent.py': v48_line = (W, L, sum(ms) / max(1, len(ms)))
    # 镜像行(自我共享市场; 阀门/份额类缺陷只在这里显形 [0902: vN9a 镜像 $36k 竞技场看不见])
    mm = []
    for i in range(per):
        try:
            me, o = play(cp, cp, seed0 + i * 37, 0); mm += [me, o]
        except Exception as e:
            print('  ⚠ 镜像局异常: %s' % str(e)[:60])
    if mm: print('%-28s 镜像            均钱$%6.0f  (%s)' % (cand[:-3], sum(mm) / len(mm), ' '.join('%.0f' % x for x in mm)))
    print('=' * 56)
    for tier in ('T0', 'T1', 'T2', 'T3', 'T4'):
        if tier in tiers:
            W, L, m, k = tiers[tier]
            print('%s 合计: %dW-%dL 总差$%+.0f  均差$%+.0f/局' % (tier, W, L, m, m / max(1, k)))
    if all_me:
        wt = sum(all_w)
        print('★配对钱差(权重>0 的对手, 家族去重计权): 均差$%+.0f/局  我方均钱$%.0f  对手均钱$%.0f  (%d 局)' % (
            sum(w_ * (a - b) for w_, a, b in zip(all_w, all_me, all_op)) / wt,
            sum(w_ * a for w_, a in zip(all_w, all_me)) / wt, sum(w_ * b for w_, b in zip(all_w, all_op)) / wt, len(all_me)))
    print('加权胜率: %.1f%%  (%.1fs)' % (100 * wsum / max(0.01, wtot), time.time() - t0))
    if v48_line:
        w, l, m = v48_line
        gate = 'PASS' if (w / max(1, w + l)) >= 0.65 else 'FAIL'
        print('★银牌闸(vs v48 ≥65%%): %s (%d-%d, $%+.0f)' % (gate, w, l, m))

if __name__ == '__main__':
    main()
