# -*- coding: utf-8 -*-
# 0914c 补丁(S1):state 卖法加「价侧」条件 —— 库存 ≤ I0(价在基准之上, 稀缺侧)的品种盈余全卖;只有过剩侧才按排水节拍计量。
#   证据:D 变体 d23-24 麦 $46(库存 9546 < 10000)仓里 29-55 麦每拍只卖 4 —— 被「产能 ≤ 排水 ⇒ 计量」误伤。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old = """        drain = drain_per_day(item, shops)
        if prod.get(item, 0) > drain + 0.5 or drain == 0:
            out[item] = have                                   # ② 吸收不掉:产出即卖(先卖先得)
"""
new = """        drain = drain_per_day(item, shops)
        inv_i = int(inv.get(item, MARKET[item][1]) or MARKET[item][1])
        if SELL_SCARCE and inv_i <= MARKET[item][1]:
            out[item] = have                                   # ⓪ 稀缺侧(库存 ≤ I0, 价 ≥ 基准):盈余全卖, 城镇还在抽(0914c:麦 $46 时仓里囤 55 麦每拍只卖 4)
        elif prod.get(item, 0) > drain + 0.5 or drain == 0:
            out[item] = have                                   # ② 吸收不掉:产出即卖(先卖先得)
"""
assert old in s; s = s.replace(old, new)
old2 = """SFERT = os.environ.get('VX_SFERT', '0') == '1'          # 莓 9/13 龄施肥 + 事件日必浇(0914 R2)"""
new2 = """SFERT = os.environ.get('VX_SFERT', '0') == '1'          # 莓 9/13 龄施肥 + 事件日必浇(0914 R2)
SELL_SCARCE = os.environ.get('VX_SCARCE', '0') == '1'    # 稀缺侧品种盈余全卖(0914c S1)"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
