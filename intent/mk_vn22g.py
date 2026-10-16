# -*- coding: utf-8 -*-
# vN22g = vN22c + 【计划选择层】(USER 0909: 「应该用动态全局规划, 而不是一条死规则反复调整」)
#
# 与之前十次失败的根本区别:
#   之前: 给某一个维度加条件规则 => 打断 200 个 CEM 联调常数之间的耦合, 信号 < 被破坏的耦合
#   本版: 不加规则, 而是在【几套各自内部自洽的完整计划向量】之间做选择
#
# 前置证据(intent/plan_crossover.py, h2h SE~300):
#   melon_cap=8: 无毛纺店 +1,318 ± 366(3.6σ) / 有毛纺店 −282 ± 310  => 变号, 组间差 3.3σ
#   cap_sheep=8: 无毛纺店   +64 ± 228        / 有毛纺店 −2,050 ± 442 => 变号, 组间差 4.3σ
#   => 单一固定计划在数学上不可能最优。而现役 melon_cap 恒 15、cut_melon 恒 17、tomato_n 恒 12,
#      9 个计划维度里 7 个跨对局【一个值都不变】(intent/plan_entropy.py)。
#
# 承诺问题: 店 d3 才开第一家 => d0-d2 无信息。因此计划在【信息事件】上重选, 已执行的不回收。
import io, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vN22c.py'
DST = '/home/mio/kaggriculture/dev/vN22g.py'
s = io.open(SRC, encoding='utf-8').read()

a = "'chain_lock': 0, 'chain_min': 0.0}"
b = ("'chain_lock': 0, 'chain_min': 0.0, "
     "'cp_mode': 0, 'cp_day': 3, 'cp_melon_noyarn': 8, 'cp_sheep_noyarn': 8, "
     "'cp_melon_yarn': 15, 'cp_sheep_yarn': 12}")
assert s.count(a) == 1, 'knob'
s = s.replace(a, b)

BLOCK = '''    # ================= 计划选择层(不是规则, 是整套计划的选择) =================
    # 依据 plan_crossover.py: 同一个数值在不同开店抽签下【变号】(melon 3.3σ / sheep 4.3σ)
    #   => 固定计划不可能最优。这里按【可观测的开店抽签】在几套计划之间选, 而不是给某一维加规则。
    # 店 d3 起可见; d0-d2 没有信息, 沿用默认计划(已种下的不回收)。
    if _P['cp_mode'] and day >= int(_P['cp_day']):
        _sh_cp = list((ctx.get('shops') or []))
        _yarn = ('YARN_STORE' in _sh_cp)
        if _yarn:
            melon_cap = min(melon_cap, int(_P['cp_melon_yarn']))
            capw['SHEEP'] = min(capw['SHEEP'], int(_P['cp_sheep_yarn']))
        else:
            melon_cap = min(melon_cap, int(_P['cp_melon_noyarn']))
            capw['SHEEP'] = min(capw['SHEEP'], int(_P['cp_sheep_noyarn']))
        tot_now = min(tot_now, capw['COW'] + capw['SHEEP'] + capw['GOOSE'])
'''
anchor = """    return {
        'capw': capw, 'tot_now': tot_now, 'hands_top': hands_top,"""
assert s.count(anchor) == 1, 'return anchor'
s = s.replace(anchor, BLOCK + anchor, 1)

# ctx 里补 shops(judge() 里已有 shops 变量)
a2 = "        'market': {'inventory': mkt.get('inventory') or {}, 'prices': mkt.get('prices') or {}},"
b2 = ("        'market': {'inventory': mkt.get('inventory') or {}, 'prices': mkt.get('prices') or {}},\n"
      "        'shops': list(shops),")
assert s.count(a2) == 1, 'ctx market'
s = s.replace(a2, b2)

ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
import importlib.util as ilu
sp = ilu.spec_from_file_location('g', DST); m = ilu.module_from_spec(sp); sp.loader.exec_module(m)
assert m._P['cp_mode'] == 0
print('自检: cp_mode 默认 0 (构造上恒等 vN22c) OK')
