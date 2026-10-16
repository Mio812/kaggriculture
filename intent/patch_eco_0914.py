# -*- coding: utf-8 -*-
# 0914 价格应对②:省饲 + 省肥(自研规则, 引擎直证):
#   省饲:单位要 FEED 的畜格, 若其产品价 ≤ ECO_FEED_PX 且该畜昨天喂过(consecutive_unfed == 0) ⇒ 改 PASS(隔天喂, 不逃;损失的只是照料奖励件, 产品本就不值钱;肥每晚照产)。
#   省肥:单位要 FERTILIZE 的作物格, 若 3 × 作物产品价 < 肥价 ⇒ 改 PASS(肥留着卖)。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
marker = "# ⚠️ Kaggle 取文件里最后一个 callable 当 agent"
block = r'''
# ---------------- 价格应对②:省饲 / 省肥(0914, 自研;机制:肥每晚必产与喂无关, 2 夜不喂才逃, 照料奖励只在喂的当晚计) ----------------
ECO = os.environ.get('VT7_ECO', '0') == '1'
ECO_FEED_PX = float(os.environ.get('VT7_ECO_FEED_PX', '15'))     # 产品价 ≤ 此值时隔天喂
ECO_FERT_K = float(os.environ.get('VT7_ECO_FERT_K', '3'))        # 3 × 作物价 < 肥价 ⇒ 不施肥
_ANIMAL_PRODUCT = {'GOOSE': 'EGG', 'COW': 'MILK', 'SHEEP': 'WOOL'}


def _eco(obs, farmer_act, hands):
    p = int(obs.get('player', 0)); farm = (obs.get('farms') or [{}])[p]
    tiles = farm.get('tiles') or []; prices = (obs.get('market') or {}).get('prices') or {}
    pos = [list(farm.get('farmer') or [0, 0])] + [list(h) for h in (farm.get('hands') or [])]
    acts = [farmer_act] + hands
    out = []
    for i, a in enumerate(acts):
        if a and i < len(pos) and a[0] in ('FEED', 'FERTILIZE'):
            x, y = pos[i]
            t = tiles[y][x] if 0 <= y < len(tiles) and 0 <= x < len(tiles[y]) else None
            if isinstance(t, dict):
                if a[0] == 'FEED' and t.get('animal'):
                    px = float(prices.get(_ANIMAL_PRODUCT.get(t['animal'], ''), 0) or 0)
                    if px <= ECO_FEED_PX and int(t.get('consecutive_unfed', 0) or 0) == 0 and not t.get('fed_today', False):
                        out.append(['PASS']); continue
                if a[0] == 'FERTILIZE' and t.get('kind') == 'PLANT' and t.get('crop'):
                    px = float(prices.get(t['crop'], 0) or 0); fp = float(prices.get('FERTILIZER', 0) or 0)
                    if ECO_FERT_K * px < fp:
                        out.append(['PASS']); continue
        out.append(a)
    return out[0], out[1:]


'''
assert marker in s; s = s.replace(marker, block + marker, 1)
old = "    return {'farmer': list(a.get('farmer') or ['PASS']), 'hands': hands_out, 'market': mkt[:10]}\n"
new = ("    farmer_out = list(a.get('farmer') or ['PASS'])\n    if ECO and step >= 144:\n        try:\n            farmer_out, hands_out = _eco(obs, farmer_out, hands_out)\n        except Exception:\n            pass\n"
       "    return {'farmer': farmer_out, 'hands': hands_out, 'market': mkt[:10]}\n")
assert old in s; s = s.replace(old, new)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('ECO layer added')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old3 = "    elif ln.startswith(\"TOMBLOCK = os.environ.get('VT7_TOMBLOCK'\"):\n"
new3 = ("    elif ln.startswith(\"ECO = os.environ.get('VT7_ECO'\"):\n        out.append('ECO = %s' % ('True' if flags.get('ECO', '0') == '1' else 'False'))\n"
        "    elif ln.startswith(\"ECO_FEED_PX = float(os.environ.get('VT7_ECO_FEED_PX'\"):\n        out.append('ECO_FEED_PX = %.1f' % float(flags.get('ECO_FEED_PX', '15')))\n"
        "    elif ln.startswith(\"ECO_FERT_K = float(os.environ.get('VT7_ECO_FERT_K'\"):\n        out.append('ECO_FERT_K = %.1f' % float(flags.get('ECO_FERT_K', '3')))\n" + old3)
assert old3 in t; t = t.replace(old3, new3); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: ECO flags')
