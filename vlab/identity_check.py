"""恒等检查: 从 set_state 检查点用「新鲜加载的同一策略」续跑, 终局钱是否与原局逐位相同。

三种口径都测:
  A) 同一 agent 对象继续 (只考验引擎 set_state)
  B) 新鲜加载 agent 继续 (考验引擎 + agent 模块状态无关性) —— 这才是规划器 rollout 的真实口径
  C) 不做 set_state, 直接用新鲜 agent 接着原 Game 跑 (只考验 agent 模块状态)
"""
import sys, os, json, copy, argparse
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import kagsim
import grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
ME = 'vN22a.py'
N = 719


def load(name, tag):
    return GA.load_agent(os.path.join(DEV, name), tag)


def run_full(seed, opp_name, tape=None):
    if tape:
        os.environ['TAPE_FILE'] = tape
    a = load(ME, 'a'); b = load(opp_name, 'b')
    g = kagsim.Game(seed)
    for t in range(N):
        g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    f = g.observe(0)['farms']
    return f[0]['money'], f[1]['money']


def run_with_checkpoint(seed, opp_name, t_ck, mode, tape=None):
    if tape:
        os.environ['TAPE_FILE'] = tape
    a = load(ME, 'a'); b = load(opp_name, 'b')
    g = kagsim.Game(seed)
    for t in range(t_ck):
        g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    ob0 = copy.deepcopy(g.observe(0))
    oppriv = copy.deepcopy(g.observe(1)['private'])
    shops = list((ob0.get('town') or {}).get('unlocked_shops') or [])
    if mode == 'C':
        g2 = g
    else:
        kagsim.set_shop_schedule(shops)
        g2 = kagsim.Game(seed)
        g2.set_state(ob0, 0, seed, oppriv)
        kagsim.set_shop_schedule([])
    if mode in ('B', 'C'):
        a = load(ME, 'a2'); b = load(opp_name, 'b2')
    ob_chk = g2.observe(0)
    same_obs = json.dumps(ob_chk, sort_keys=True, default=str) == json.dumps(ob0, sort_keys=True, default=str)
    for t in range(t_ck, N):
        g2.step(a.agent(g2.observe(0)), b.agent(g2.observe(1)))
    f = g2.observe(0)['farms']
    return f[0]['money'], f[1]['money'], same_obs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seeds', default='1510000,1520000,1530000')
    ap.add_argument('--opps', default='vF1_r5.py,v_pk58.py,v48_agent.py,v_ik.py')
    ap.add_argument('--cks', default='72,168,336,504')
    ap.add_argument('--tape', default='')
    a = ap.parse_args()
    seeds = [int(x) for x in a.seeds.split(',')]
    opps = a.opps.split(',')
    cks = [int(x) for x in a.cks.split(',')]
    print('%-9s %-14s %5s %13s %13s | %-32s' % ('seed', 'opp', 'ck', 'true_me', 'true_opp', 'A/B/C  (dme,dopp) obs_eq'))
    for opp in opps:
        for seed in seeds:
            tm, to = run_full(seed, opp, a.tape or None)
            for ck in cks:
                out = []
                for mode in ('A', 'B', 'C'):
                    m, o, se = run_with_checkpoint(seed, opp, ck, mode, a.tape or None)
                    out.append('%s:(%+.0f,%+.0f)%s' % (mode, m - tm, o - to, 'obs=' + ('Y' if se else 'N') if mode == 'B' else ''))
                print('%-9d %-14s %5d %13.0f %13.0f | %s' % (seed, opp, ck, tm, to, '  '.join(out)))


if __name__ == '__main__':
    main()
