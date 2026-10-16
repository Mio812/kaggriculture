# -*- coding: utf-8 -*-
# 0914d:计划表驱动施肥 —— PLAN[d]['fert'] = {'STRAWBERRY': 1, 'WHEAT': 1} 时按计划施肥(LP 已在其经济里决定过, 不再走价格闸;仍受仓里肥量限制)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()

old1 = """        if pl['crop'] == 'WHEAT' and 1 <= age <= 2 and pl['fert'] < day:
            fert_jobs.append(tile)
        elif pl['crop'] == 'STRAWBERRY' and (9 <= age <= 11 or 13 <= age <= 15) and pl['fert'] < day and SFERT:
"""
new1 = """        if pl['crop'] == 'WHEAT' and 1 <= age <= 2 and pl['fert'] < day:
            fert_jobs.append(tile)
        elif pl['crop'] == 'STRAWBERRY' and (9 <= age <= 11 or 13 <= age <= 15) and pl['fert'] < day and (SFERT or _plan_fert.get('STRAWBERRY')):
"""
assert old1 in s; s = s.replace(old1, new1)

old2 = """    fert_jobs = []                                     # 肥料是投入品(引擎:麦施肥后每天 +2;莓 9 龄施肥满产提前 4 天;瓜无用)
    sfert_jobs = []
"""
new2 = """    fert_jobs = []                                     # 肥料是投入品(引擎:麦施肥后每天 +2;莓 9 龄施肥满产提前 4 天;瓜无用)
    sfert_jobs = []
    _plan_fert = p.get('fert') or {}                   # 0914d:计划表(LP)指定的施肥作物
"""
assert old2 in s; s = s.replace(old2, new2)

old3 = """    fert_jobs = fert_jobs[:fert_have] if (os.environ.get('VX_FERT', '0') == '1' and _px_ok and _slack) else []   # 默认关:0914 实测状态闸版仍 −4k(52.7k vs 56.7k)
"""
new3 = """    if _plan_fert.get('WHEAT'):
        fert_jobs = fert_jobs[:fert_have]              # 0914d:LP 计划要求麦施肥 ⇒ 不走价格/工时闸
    else:
        fert_jobs = fert_jobs[:fert_have] if (os.environ.get('VX_FERT', '0') == '1' and _px_ok and _slack) else []   # 默认关:0914 实测状态闸版仍 −4k(52.7k vs 56.7k)
"""
assert old3 in s; s = s.replace(old3, new3)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
