# 把「宽菜单」拆成四个独立旋钮, 以便一次一个变量地归因:
#   wide_menu  发射器第二遍(可逆动作全开 / 不可逆恢复引擎门)  <- 真正抬命中率的那个
#   wide_reach 去掉 reach 截断 d > 23-hour
#   wide_admit 去掉准入闸 o[0] <= 0
#   wide_extra PASS + 放开的 pickup / pickup_animal / plant
import io

p = '/mnt/d/kaggle/kaggriculture/feat/mk_wide.py'
s = io.open(p, encoding='utf-8').read()

a = '"\'chain_min\': 0.0, \'wide_menu\': 0}"'
b = '"\'chain_min\': 0.0, \'wide_menu\': 0, \'wide_reach\': 0, \'wide_admit\': 0, \'wide_extra\': 0}"'
assert s.count(a) == 1, 'knob-decl'
s = s.replace(a, b)

a = 'assert s.count("\'wide_menu\': 0}") == 1'
b = 'assert s.count("\'wide_extra\': 0}") == 1'
assert s.count(a) == 1, 'knob-assert'
s = s.replace(a, b)

a = "not _P.get('wide_menu') and d > 23 - hour"
assert s.count(a) == 2, ('reach', s.count(a))
s = s.replace(a, "not _P.get('wide_reach') and d > 23 - hour")

a = "if o[0] <= 0 and not _P.get('wide_menu'): continue"
assert s.count(a) == 1, 'admit'
s = s.replace(a, "if o[0] <= 0 and not _P.get('wide_admit'): continue")

a = 'UO_NEW = """        if _P.get(\'wide_menu\'):'
assert s.count(a) == 1, 'extra'
s = s.replace(a, 'UO_NEW = """        if _P.get(\'wide_extra\'):')

io.open(p, 'w', encoding='utf-8').write(s)
print('mk_wide.py: 四旋钮拆开 (wide_menu / wide_reach / wide_admit / wide_extra)')
