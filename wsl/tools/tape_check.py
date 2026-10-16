# 磁带体检(每日步骤 H): 池内每条磁带在竞技场种子 1500000 上 solo, 与原生 bank 比; 坏带(< 60%)剔除; 同族(首 100 步动作哈希)只留最新 1 条
# 用法: python tape_check.py [--apply]   (不带 --apply 只报告)
import os, sys, json, re, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA
import kagsim
DEV = GA.DEV
POOL = '/mnt/d/kaggle/data/opp_live/pool.json'
class Pass:
    def agent(self, obs): return {'farmer': ['PASS'], 'hands': [], 'market': []}
def solo(path, seed=1500000):
    a = GA.load_agent(path, 't'); g = kagsim.Game(seed); acts = []
    for si in range(720):
        act = a.agent(g.observe(0))
        if si < 100: acts.append(act)
        g.step(act, Pass().agent(g.observe(1)))
    h = hashlib.sha1(json.dumps(acts, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]
    return g.observe(0)['farms'][0]['money'], h
def main():
    apply = '--apply' in sys.argv
    pool = json.load(open(POOL)) if os.path.exists(POOL) else []
    rows = []
    for nm in pool:
        p = os.path.join(DEV, nm + '.py')
        if not os.path.exists(p): rows.append((nm, None, None, 'MISSING')); continue
        m = re.search(r'_(\d+)k$', nm); native = int(m.group(1)) * 1000 if m else None
        try:
            money, h = solo(p)
        except Exception as e:
            rows.append((nm, None, None, 'ERR ' + str(e)[:50])); continue
        verdict = 'OK'
        if native and money < 0.7 * native: verdict = "BAD(<70%)"   # s1295 solo 62% 但共享局塌到 $34k(送 16 胜 + 抬均钱 $2k): 阈值 60→70
        rows.append((nm, money, h, verdict))
    # 同族去重: 同 h 保留列表中最靠前的(pool 按新→旧)
    seen = {}; keep = []
    for nm, money, h, v in rows:
        if v != 'OK': continue
        if h in seen: v = 'DUP(of %s)' % seen[h]; continue
        seen[h] = nm; keep.append(nm)
    print('%-28s %8s %16s %s' % ('tape', 'solo', 'h100', 'verdict'))
    for nm, money, h, v in rows:
        dup = '' if v != 'OK' else ('' if nm in keep else 'DUP')
        print('%-28s %8s %16s %s %s' % (nm, ('%.0f' % money) if money else '-', h or '-', v, dup))
    print('保留 %d / %d' % (len(keep), len(pool)))
    if apply:
        json.dump(keep, open(POOL, 'w')); print('pool.json 已更新')
if __name__ == '__main__':
    main()
