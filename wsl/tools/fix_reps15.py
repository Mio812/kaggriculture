# 修 make_vN12a.py 的 REPS15 段(bash 转义把 \n 变成了真换行): 用 print(..., file=stderr) 重写, 不含转义换行
p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
i = s.index('# ===== 派工决策转储')
j = s.index('ast.parse(s)')
NL = chr(10)
body = [
    "    for ui in range(n_units):",
    "        if ops[ui] is None: ops[ui] = ['PASS']",
    "    if _DBG and ('%d:%d' % (day, hour)) in _DBG:",
    "        import sys as _sys",
    "        print('--- DISPATCH d%d h%d units=%d tasks=%d ---' % (day, hour, n_units, len(tasks)), file=_sys.stderr)",
    "        for ui in range(n_units):",
    "            print('  u%-2d @%s -> %s last=%s' % (ui, units[ui], ops[ui], _LAST.get(ui)), file=_sys.stderr)",
    "        _left = [x for x in tasks if not x.get('taken') and x['kind'] in ('CARE', 'COLLECT_FERTILIZER', 'FEED')]",
    "        for x in _left[:12]:",
    "            _d = min(abs(units[i][0] - x['tile'][0]) + abs(units[i][1] - x['tile'][1]) for i in range(n_units))",
    "            print('  未接 %s @%s val=%.0f 最近单位距离 %d' % (x['kind'], x['tile'], x['val'], _d), file=_sys.stderr)",
    "        print('  任务估值样本: ' + ' '.join('%s:%.0f' % (x['kind'][:5], x['val']) for x in tasks[:40]), file=_sys.stderr)",
]
old = "    for ui in range(n_units):" + NL + "        if ops[ui] is None: ops[ui] = ['PASS']"
new = NL.join(body)
seg = (
    "# ===== 派工决策转储(排障用, 环境变量 DISPATCH_DEBUG=\"18:8,18:14\"): 每小时各单位选了什么, 以及没人接的照料/收肥任务 =====" + NL
    + "OLD15 = " + repr(old) + NL
    + "NEW15 = " + repr(new) + NL
    + "assert s.count(OLD15) == 1, ('ANCHOR15', s.count(OLD15))" + NL
    + "s = s.replace(OLD15, NEW15)" + NL
    + "s = s.replace('_LAST = {}', '_LAST = {}' + chr(10) + 'import os as _os' + chr(10) + \"_DBG = set((_os.environ.get('DISPATCH_DEBUG') or '').split(',')) - {''}\", 1)" + NL
    + "assert '_DBG = set' in s" + NL
)
s = s[:i] + seg + s[j:]
open(p, 'w', encoding='utf-8').write(s)
print('REPS15 segment rewritten')
