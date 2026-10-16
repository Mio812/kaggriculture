# 堵侧信道: 加宽的任务(w=1)不许进任何【原逻辑的聚合量】。
#   due_total  = FERTILIZE 任务数 -> 喂给 pickup(FERTILIZER) 的决策; 被污染后单位去取不需要的肥
#   _zcnt      = 分区任务计数(zone_k=1.0 时惰性, 仍一并封住)
# 封住之后, wide_menu=1 且 bc_mode=0 必须与 vN22a 逐步逐字节相同 —— 这是构造上的恒等, 不是调参调出来的。
import io

p = '/mnt/d/kaggle/kaggriculture/feat/mk_wide.py'
s = io.open(p, encoding='utf-8').read()

EXTRA = '''
# 6) 侧信道: 加宽任务不许进原逻辑的聚合量
DUE_OLD = "    due_total = sum(1 for x in tasks if x['kind'] == 'FERTILIZE')"
DUE_NEW = "    due_total = sum(1 for x in tasks if x['kind'] == 'FERTILIZE' and not x.get('w'))"
ZC_OLD = "        if x.get('tile') is not None: _zcnt[_zone(x['tile'])] = _zcnt.get(_zone(x['tile']), 0) + 1"
ZC_NEW = "        if x.get('tile') is not None and not x.get('w'): _zcnt[_zone(x['tile'])] = _zcnt.get(_zone(x['tile']), 0) + 1"
'''
assert 'DUE_OLD' not in s
s = s.replace("\nJOBS = [(", EXTRA + "\nJOBS = [(", 1)

add = """    assert s.count(DUE_OLD) == 1, ('anchor:due', SRC)
    s = s.replace(DUE_OLD, DUE_NEW)
    assert s.count(ZC_OLD) == 1, ('anchor:zcnt', SRC)
    s = s.replace(ZC_OLD, ZC_NEW)
"""
anchor = "    assert s.count(UO_OLD) >= 1, ('anchor:uo', SRC)"
assert s.count(anchor) == 1
s = s.replace(anchor, add + anchor)
io.open(p, 'w', encoding='utf-8').write(s)
print('mk_wide.py: 封住 due_total / _zcnt 两条侧信道')

# check_wide.py: 恒等判据升级为 wide_menu=1 也必须等于 vN22a
p2 = '/mnt/d/kaggle/kaggriculture/feat/check_wide.py'
c = io.open(p2, encoding='utf-8').read()
c = c.replace("print('=== 1) wide_menu=0 恒等对照 (vNE9_bc vs vN22a) ===')",
              "print('=== 1) 恒等对照: wide_menu=0 与 wide_menu=1 都必须 == vN22a(不装网络时) ===')")
c = c.replace("""bad = 0
for tp in tapes[:3]:""", """bad = 0
for WM in (0, 1):
 for tp in tapes[:3]:""")
c = c.replace("""    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22a.py', 'a')
    b = GA.load_agent(DEV + '/vNE9_bc.py', 'b')
    b._P['wide_menu'] = 0""", """    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22a.py', 'a')
    b = GA.load_agent(DEV + '/vNE9_bc.py', 'b')
    b._P['wide_menu'] = WM""")
c = c.replace("""    if first:
        print('   ⛔ %s 第 %d 步就不同\\n      vN22a: %s\\n      vNE9 : %s' % first)
print('   %s (%d/3 条录带出现分歧)' % ('恒等 OK' if bad == 0 else '⛔ 不恒等, 补丁破坏了原逻辑', bad))""",
"""    if first:
        print('   ⛔ wide_menu=%d %s 第 %d 步就不同\\n      vN22a: %s\\n      vNE9 : %s' % ((WM,) + first))
print('   %s (%d/6 组出现分歧)' % ('恒等 OK' if bad == 0 else '⛔ 不恒等, 加宽候选漏进了原逻辑', bad))""")
# 内层循环需要缩进
lines = c.split('\n')
out = []
inloop = False
for ln in lines:
    if ln.startswith(' for tp in tapes[:3]:'):
        inloop = True
        out.append(ln)
        continue
    if inloop:
        if ln.startswith('    ') or ln.strip() == '':
            out.append((' ' + ln) if ln.strip() else ln)
            continue
        inloop = False
    out.append(ln)
c = '\n'.join(out)
io.open(p2, 'w', encoding='utf-8').write(c)
import ast
ast.parse(c)
print('check_wide.py: 恒等判据升级(wide_menu=0 和 1 都测, 6 组)')
