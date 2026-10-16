# -*- coding: utf-8 -*-
# 开跑任何旋钮实验【之前】必须先跑这个。USER 0909:「我们有些自己做过的但是并没有记住并避免」
# 用法: preflight.py cap_goose px_forecast route_mode ...
# 它只做一件事: 把 RUNS.md(台账) + memory 里所有提到该旋钮/关键词的行摆出来, 让「已判决」无法被绕过。
import io, os, re, sys, glob
RUNS_P = '/mnt/d/kaggle/kaggriculture/RUNS.md'
MEMD = r'C:\Users\Mio\.claude\projects\C--Users-Mio-Documents-kaggle-pokemon\memory'
VERDICT = re.compile(r'⛔|判负|判死|关闭|否决|不立项|全负|为负|null|撤回|不提升|未过|拒|σ|pp|[-+]\d{3,}')

def scan(term):
    runs = io.open(RUNS_P, encoding='utf-8', errors='replace').read().split('\n')
    hit = [(i + 1, l.strip()) for i, l in enumerate(runs) if term in l]
    strong = [(i, l) for i, l in hit if VERDICT.search(l)]
    print('=' * 100)
    print('【%s】RUNS.md 命中 %d 行, 其中带判决字样 %d 行' % (term, len(hit), len(strong)))
    print('=' * 100)
    if not hit:
        print('  ✅ 台账里没有 —— 这才是「没试过」')
    for i, l in (strong or hit)[:6]:
        print('  L%-5d %s' % (i, re.sub(r'\s+', ' ', l)[:240]))
    mm = []
    for f in glob.glob(os.path.join(MEMD, '*.md')):
        t = io.open(f, encoding='utf-8', errors='replace').read()
        if term in t:
            for ln in t.split('\n'):
                if term in ln:
                    mm.append((os.path.basename(f), ln.strip()[:200])); break
    if mm:
        print('  --- memory ---')
        for f, ln in mm[:4]:
            print('  %-38s %s' % (f, ln))
    print()

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('用法: preflight.py <旋钮或关键词> [...]'); sys.exit(1)
    for t in sys.argv[1:]:
        scan(t)
