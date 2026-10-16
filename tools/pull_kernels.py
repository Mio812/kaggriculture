# -*- coding: utf-8 -*-
# 0925(USER「尝试新的模型」):按给定 ref 列表拉公开 kernel 并提取 agent(复用 kernel_watch 的 extract_main / 日预算账本)。⛔ 不提交任何东西。
#   用法: python tools/pull_kernels.py ref1 ref2 ...     (计入 kernels pull 日预算 ≤10)
import os, sys, glob, subprocess
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kernel_watch as KW
env = dict(os.environ)
used = KW.pulls_today(); cap = max(0, 10 - used)
refs = sys.argv[1:]
print('今日 kernels pull 已用 %d/10, 本次上限 %d, 请求 %d' % (used, cap, len(refs)))
for r in refs[:cap]:
    d = os.path.join(KW.KDIR, r.replace('/', '_')); os.makedirs(d, exist_ok=True)
    p = subprocess.run([KW.KG, 'kernels', 'pull', r, '-p', d], capture_output=True, text=True, env=env, timeout=300); KW.ledger('kernels_pull')
    nbs = glob.glob(d + '/*.ipynb') + glob.glob(d + '/*.py')
    if not nbs: print('  ⚠️ 拉取无文件 %s: %s' % (r, (p.stdout + p.stderr).strip()[-120:])); continue
    out = os.path.join(KW.DEV, 'ext_%s.py' % r.replace('/', '_').replace('-', '_')[:60])
    try:
        how = KW.extract_main(nbs[0], out) if nbs[0].endswith('.ipynb') else None
        print('  %s %s → %s (%s)' % ('✅' if how else '·', r, os.path.basename(out) if how else os.path.basename(nbs[0]), how or '未识别内嵌 main.py, 需手工看'))
    except Exception as e: print('  ⚠️ 提取失败 %s: %s' % (r, e))
