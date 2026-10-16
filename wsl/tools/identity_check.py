#!/usr/bin/env python3
"""identity_check.py: 校验两份 dev/*.py agent 代码行为是否逐字节相同(vN13 三层重构验收工具)。

用法:
    python identity_check.py vN12u.py vN13a.py

做两件事:
  1) 24 局终局钱数校验: 6 个种子 x 2 个对手(vT_kenjo158.py / vF1_r5.py) x 双席位, kagsim.set_fixed_shops(True),
     用 grand_arena.GA.play() 各跑一局, 断言候选 A/B 双方(我方+对手)终局钱数逐局完全相等。
  2) 逐步动作校验: 抽 2 个种子, 用 GA.load_agent 分别加载 A/B 在两个席位上的 4 份模块实例, 用 A 自己的动作
     驱动同一局 kagsim 对局(720 步), 每步把同一份 obs 喂给 A/B, 断言两边返回的动作字典逐步完全相等。
"""
import sys, os, time

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS_DIR)
import kagsim
import grand_arena as GA

SEEDS = [1510000, 1520000, 1530000, 2510000, 2520000, 2530000]
OPPONENTS = ['vT_kenjo158.py', 'vF1_r5.py']


def resolve(name):
    if os.path.isabs(name) and os.path.exists(name):
        return name
    path = os.path.join(GA.DEV, name)
    assert os.path.exists(path), '找不到候选文件: %s' % path
    return path


def check_money_identity(a_path, b_path):
    kagsim.set_fixed_shops(True)
    n_games = 0
    n_mismatch = 0
    for seed in SEEDS:
        for opp_name in OPPONENTS:
            opp_path = resolve(opp_name)
            for seat in (0, 1):
                n_games += 1
                a_me, a_op = GA.play(a_path, opp_path, seed, seat)
                b_me, b_op = GA.play(b_path, opp_path, seed, seat)
                ok = (a_me == b_me) and (a_op == b_op)
                if not ok:
                    n_mismatch += 1
                mark = 'OK' if ok else '*** MISMATCH ***'
                print('  seed=%d opp=%-18s seat=%d | A(me=%.6f op=%.6f) B(me=%.6f op=%.6f) %s' % (
                    seed, opp_name, seat, a_me, a_op, b_me, b_op, mark))
    print('==== 终局钱数校验: %d/%d 局一致 ====' % (n_games - n_mismatch, n_games))
    return n_mismatch == 0, n_games


def check_stepwise_identity(a_path, b_path, seeds):
    """用参照方 A 自己的动作驱动对局(镜像自打自), 每步把同一份 obs 分别喂给 A、B 在两个席位上的模块实例,
    断言双方返回的动作字典(farmer/hands/market)逐步完全相等。用 A 的动作推进引擎, 保证 A/B 全程看到同一条
    观测轨迹, 不会因为动作分叉而分叉出两条不同的局面。"""
    kagsim.set_fixed_shops(True)
    all_ok = True
    for seed in seeds:
        a_seat0 = GA.load_agent(a_path, 'a0')
        a_seat1 = GA.load_agent(a_path, 'a1')
        b_seat0 = GA.load_agent(b_path, 'b0')
        b_seat1 = GA.load_agent(b_path, 'b1')
        g = kagsim.Game(seed)
        mism = 0
        printed = 0
        for step in range(720):
            obs0 = g.observe(0)
            obs1 = g.observe(1)
            act_a0 = a_seat0.agent(obs0)
            act_b0 = b_seat0.agent(obs0)
            act_a1 = a_seat1.agent(obs1)
            act_b1 = b_seat1.agent(obs1)
            if act_a0 != act_b0:
                mism += 1
                if printed < 3:
                    print('  [MISMATCH] seed=%d step=%d seat=0 day=%d hour=%d\n    A=%r\n    B=%r' % (
                        seed, step, obs0['day'], obs0['hour'], act_a0, act_b0)); printed += 1
            if act_a1 != act_b1:
                mism += 1
                if printed < 3:
                    print('  [MISMATCH] seed=%d step=%d seat=1 day=%d hour=%d\n    A=%r\n    B=%r' % (
                        seed, step, obs1['day'], obs1['hour'], act_a1, act_b1)); printed += 1
            # 用 A 自己的动作推进引擎(参照方自打自, 两边全程看同一条轨迹的 obs)
            g.step(act_a0, act_a1)
        ok = (mism == 0)
        if not ok: all_ok = False
        print('  seed=%d: %d/%d 次比较(720步x2席=1440)一致  %s' % (seed, 1440 - mism, 1440, 'OK' if ok else '*** MISMATCH ***'))
    return all_ok


def main():
    if len(sys.argv) != 3:
        print('用法: python identity_check.py <候选A.py> <候选B.py>')
        sys.exit(1)
    a_path = resolve(sys.argv[1])
    b_path = resolve(sys.argv[2])
    assert os.path.exists(a_path) and os.path.getsize(a_path) > 4000, 'A 文件缺失/过小: %s' % a_path
    assert os.path.exists(b_path) and os.path.getsize(b_path) > 4000, 'B 文件缺失/过小: %s' % b_path
    t0 = time.time()
    print('候选 A: %s' % a_path)
    print('候选 B: %s' % b_path)
    print()
    print('=== ①24 局终局钱数校验(6 种子 x 2 对手 x 双席, set_fixed_shops(True)) ===')
    money_ok, n_games = check_money_identity(a_path, b_path)
    print()
    print('=== ②逐步动作校验(2 种子 x 720 步 x 双席) ===')
    step_ok = check_stepwise_identity(a_path, b_path, SEEDS[:2])
    print()
    print('=== 结论 ===')
    print('①终局钱数 %d/%d 一致: %s' % (n_games, n_games, money_ok))
    print('②逐步动作全程一致: %s' % step_ok)
    print('总用时 %.1fs' % (time.time() - t0))
    sys.exit(0 if (money_ok and step_ok) else 2)


if __name__ == '__main__':
    main()
