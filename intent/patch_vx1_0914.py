# -*- coding: utf-8 -*-
# 0914 补丁:R1 口粮 = 今天缺口(VX_FEED=today);R2 莓 9/13 龄施肥 + 事件日(奇数龄)必浇(VX_SFERT=1)。全部 env 门控, 默认关。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()

old1 = """    days_buf = 3 if day == 0 else (2 if cash >= 300 else 1)        # d0 有 3000 现金时囤 3 天口粮(路线 d0 买 13 麦);之后 d1-d3 现金 30-100 买不起口粮 = 畜群饿逃的根源
    wheat_need = days_buf * n_feed + 1
"""
new1 = """    days_buf = 3 if day == 0 else (2 if cash >= 300 else 1)        # d0 有 3000 现金时囤 3 天口粮(路线 d0 买 13 麦);之后 d1-d3 现金 30-100 买不起口粮 = 畜群饿逃的根源
    wheat_need = days_buf * n_feed + 1
    if FEED_MODE == 'today':
        wheat_need = n_feed                                         # 0914:只买今天的(路线 d0 买 13 卖回 8;d17 起麦 $43 时囤 39 麦 = 每天 $900 买高价饲料, 自种的麦反而不卖)
"""
assert old1 in s; s = s.replace(old1, new1)

old2 = """        if pl['crop'] == 'WHEAT' and 1 <= age <= 2 and pl['fert'] < day:
            fert_jobs.append(tile)
        elif pl['crop'] == 'STRAWBERRY' and 8 <= age <= 9 and pl['fert'] < day:
            fert_jobs.append(tile)
    fert_have = shed.get('FERTILIZER', 0)
"""
new2 = """        if pl['crop'] == 'WHEAT' and 1 <= age <= 2 and pl['fert'] < day:
            fert_jobs.append(tile)
        elif pl['crop'] == 'STRAWBERRY' and (9 <= age <= 11 or 13 <= age <= 15) and pl['fert'] < day and SFERT:
            sfert_jobs.append((0 if age in (9, 13) else 1, age, tile))   # 引擎:结果事件在 9/11/13/15 龄日终, 施肥有效期 2 天 ⇒ 9 龄一次盖 9+11、13 龄一次盖 13+15, 每次 +2 件(需当日浇水)
    fert_have = shed.get('FERTILIZER', 0)
    sfert_jobs = [t for _k, _a, t in sorted(sfert_jobs)][:fert_have]
    fert_have -= len(sfert_jobs)
"""
assert old2 in s; s = s.replace(old2, new2)

old3 = """    fert_jobs = []                                     # 肥料是投入品(引擎:麦施肥后每天 +2;莓 9 龄施肥满产提前 4 天;瓜无用)
"""
new3 = """    fert_jobs = []                                     # 肥料是投入品(引擎:麦施肥后每天 +2;莓 9 龄施肥满产提前 4 天;瓜无用)
    sfert_jobs = []
"""
assert old3 in s; s = s.replace(old3, new3)

old4 = """    fert_jobs = fert_jobs[:fert_have] if (os.environ.get('VX_FERT', '0') == '1' and _px_ok and _slack) else []   # 默认关:0914 实测状态闸版仍 −4k(52.7k vs 56.7k)
"""
new4 = """    fert_jobs = fert_jobs[:fert_have] if (os.environ.get('VX_FERT', '0') == '1' and _px_ok and _slack) else []   # 默认关:0914 实测状态闸版仍 −4k(52.7k vs 56.7k)
    fert_jobs = fert_jobs + sfert_jobs
"""
assert old4 in s; s = s.replace(old4, new4)

old5 = """        if pl['dry'] >= 1 or in_window or age <= 0:
"""
new5 = """        event_day = SFERT and bool(c) and c['ongoing'] and age >= c['fyd'] - 1 and (age - (c['fyd'] - 1)) % max(1, c['interval']) == 0   # 结果事件日(莓 9/11/13/15 龄)当天必浇, 施肥加成才生效
        if pl['dry'] >= 1 or in_window or age <= 0 or event_day:
"""
assert old5 in s; s = s.replace(old5, new5)

old6 = """SELL_MODE = os.environ.get('VX_SELL', 'state')"""
new6 = """SELL_MODE = os.environ.get('VX_SELL', 'state')
FEED_MODE = os.environ.get('VX_FEED', 'buffer')        # today = 口粮只买今天的缺口(0914 R1);buffer = 旧的 1-3 天缓冲
SFERT = os.environ.get('VX_SFERT', '0') == '1'          # 莓 9/13 龄施肥 + 事件日必浇(0914 R2)"""
assert old6 in s; s = s.replace(old6, new6)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
