# 让 reach / admit 两道闸也只挡【贪心】, 不挡【网络的候选集】。
#   reach: 原来是 continue(整个候选消失) -> 改成照常产出但标 w=1
#   admit: 原来是 o[0] <= 0 就 continue -> 改成进 _bc_rows, 但 best 额外要求 o[0] > 0
# 这样四个旋钮任意组合下, 贪心看到的都恰是 vN22a 的菜单 => 恒等; 网络看到全集。
import io

p = '/mnt/d/kaggle/kaggriculture/feat/mk_wide.py'
s = io.open(p, encoding='utf-8').read()

# reach 闸: 不再 continue, 而是标记
a = 'REACH_NEW = "                if _P[\'reach_gate\'] and not _P.get(\'wide_reach\') and d > 23 - hour: continue   # 今天走不到"'
b = ('REACH_NEW = ("                if _P[\'reach_gate\'] and d > 23 - hour:\\n"\n'
     '              "                    if not _P.get(\'wide_reach\'): continue   # 今天走不到\\n"\n'
     '              "                    base.append((_score(x, d, tile), d, ti, tile, False, 1)); continue")')
assert s.count(a) == 1, 'reach1'
s = s.replace(a, b)

a2 = 'REACH_NEW2 = "                if _P[\'reach_gate\'] and not _P.get(\'wide_reach\') and d > 23 - hour: continue\\n"'
b2 = ('REACH_NEW2 = ("                if _P[\'reach_gate\'] and d > 23 - hour:\\n"\n'
      '               "                    if not _P.get(\'wide_reach\'): continue\\n"\n'
      '               "                    _wf = 1\\n")')
assert s.count(a2) == 1, 'reach2'
s = s.replace(a2, b2)

EXTRA = '''
# 7) base 元组扩成 6 位(末位 = reach 标记); best 额外要求 o[0] > 0(与原版 o[0]<=0 continue 等价)
BASE_OLD = "                base.append((_score(x, d, tile), d, ti, tile, False))"
BASE_NEW = "                base.append((_score(x, d, tile), d, ti, tile, False, 0))"
BASEB_OLD = "                base.append((None, None, ti, None, True)); continue"
BASEB_NEW = "                base.append((None, None, ti, None, True, 0)); continue"
UNPACK_OLD = "        for _sc, d, ti, tile, isb in base:"
UNPACK_NEW = "        for _sc, d, ti, tile, isb, _rw in base:"
TASKW_OLD = "            opts.append((_sc, d, ('task', ti, tile), x.get('w', 0)))"
TASKW_NEW = "            opts.append((_sc, d, ('task', ti, tile), max(x.get('w', 0), _rw)))"
BLD_OLD = "                if _P['reach_gate'] and d > 23 - hour:\\n                    if not _P.get('wide_reach'): continue\\n                    _wf = 1\\n"
BLD_NEW = "                if _P['reach_gate'] and d > 23 - hour:\\n                    if not _P.get('wide_reach'): continue\\n                    _rw = 1\\n"
BEST_OLD = "                if not o[3] and (best is None or o[0] > best[0]): best = (o[0], ui, o[2])"
BEST_NEW = "                if o[0] > 0 and not o[3] and (best is None or o[0] > best[0]): best = (o[0], ui, o[2])"
'''
assert 'BASE_OLD' not in s
s = s.replace("\nJOBS = [(", EXTRA + "\nJOBS = [(", 1)

add = """    for _o, _n in ((BASE_OLD, BASE_NEW), (BASEB_OLD, BASEB_NEW), (UNPACK_OLD, UNPACK_NEW),
                   (TASKW_OLD, TASKW_NEW), (BLD_OLD, BLD_NEW), (BEST_OLD, BEST_NEW)):
        assert s.count(_o) == 1, ('anchor:base6', SRC, _o[:40])
        s = s.replace(_o, _n)
"""
anchor = "    assert s.count(UO_OLD) >= 1, ('anchor:uo', SRC)"
assert s.count(anchor) == 1
s = s.replace(anchor, add + anchor)
io.open(p, 'w', encoding='utf-8').write(s)
print('mk_wide.py: reach/admit 改成只挡贪心, 四旋钮全开仍恒等')
