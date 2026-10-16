# 竞技场:配对种子 x 双席位 A/B 评测(PTCG 测量纪律 day0 版)
# 用法: python arena.py agentA agentB [n_seeds] [seed0]
import sys, json
from kaggle_environments import make

def run_pair(a, b, seed):
    out = []
    for order, (p0, p1) in enumerate([(a, b), (b, a)]):
        env = make('kaggriculture', configuration={'seed': seed})
        env.run([p0, p1])
        r0, r1 = env.state[0]['reward'] or 0, env.state[1]['reward'] or 0
        # 归一:始终以 a 的视角记 (a钱, b钱)
        am, bm = (r0, r1) if order == 0 else (r1, r0)
        out.append((am, bm))
    return out

def main():
    a, b = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    s0 = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
    W = L = D = 0
    diffs = []
    for i in range(n):
        seed = s0 + i
        for am, bm in run_pair(a, b, seed):
            if am > bm: W += 1
            elif am < bm: L += 1
            else: D += 1
            diffs.append(am - bm)
            print('  seed=%d  A=%.0f B=%.0f  %s' % (seed, am, bm, 'W' if am > bm else ('L' if am < bm else 'D')), flush=True)
    ng = len(diffs)
    print('=== %s vs %s: %dW-%dL-%dD (%.0f%%)  均差 %+.0f  中位差 %+.0f' % (
        a, b, W, L, D, 100.0 * W / max(ng, 1), sum(diffs) / max(ng, 1), sorted(diffs)[ng // 2]))

if __name__ == '__main__':
    main()
