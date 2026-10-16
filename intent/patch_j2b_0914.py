# -*- coding: utf-8 -*-
# 0914 J2b:语料库每键 200 条(862 带)+ 决策后按「下一个键」在中间步预解压 + 候选按店序前缀匹配/ bank 排序 + 上限 200(预算闸兜底)。
#   打包器索引 meta 加 shops;_corpus_load 存 meta;_corpus_prep(step) 每步解压 3 条;_j1c_repick 排序与上限。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
assert '_corpus_prep' not in s
# 1) _corpus_load: 保存 meta(keys/bank/shops)
old = "        _CORPUS['ids'] = ids; _CORPUS['key_of'] = {v: k for k, v in ids.items()}; _CORPUS['src'] = tapes_src\n"
new = "        _CORPUS['ids'] = ids; _CORPUS['key_of'] = {v: k for k, v in ids.items()}; _CORPUS['src'] = tapes_src; _CORPUS['meta'] = {ids[k]: m for k, m in L['meta'].items()}\n"
assert old in s; s = s.replace(old, new, 1)
old_dev = "            L0 = json.load(open(CORPUS_LIB)); L = {'from': L0.get('from', 216), 'by_key': L0['by_key'], 'meta': {k: {'keys': t.get('keys') or {}, 'bank': t.get('bank')} for k, t in L0['tapes'].items()}}; tapes_src = {k: t['suffix'] for k, t in L0['tapes'].items()}\n"
new_dev = "            L0 = json.load(open(CORPUS_LIB)); L = {'from': L0.get('from', 216), 'by_key': L0['by_key'], 'meta': {k: {'keys': t.get('keys') or {}, 'bank': t.get('bank'), 'shops': t.get('shops')} for k, t in L0['tapes'].items()}}; tapes_src = {k: t['suffix'] for k, t in L0['tapes'].items()}\n"
assert old_dev in s; s = s.replace(old_dev, new_dev, 1)
# 2) _corpus_prep + 候选排序
old2 = "def _corpus_get(rid):\n"
new2 = '''def _corpus_matches(step_key, mykey):
    """本步键相同的语料带 id 列表(by_key 优先 + 全表扫)"""
    out = list((_CORPUS.get('by_key') or {}).get(step_key, {}).get(mykey, []))
    seen = set(out)
    for rid, m in (_CORPUS.get('meta') or {}).items():
        if rid not in seen and (m.get('keys') or {}).get(step_key) == mykey: out.append(rid); seen.add(rid)
    return out


def _corpus_rank(rids, shops_now):
    """按店序前缀匹配数(降序)再按 bank(降序)排"""
    def score(rid):
        m = (_CORPUS.get('meta') or {}).get(rid) or {}; sh = m.get('shops') or []
        pref = sum(1 for i in range(min(len(shops_now), len(sh))) if sh[i] == shops_now[i])
        return (-pref, -(m.get('bank') or 0))
    return sorted(rids, key=score)


def _corpus_prep(step):
    """决策后按下一个再选步的键预解压语料带(每步 3 条), 让再选时只剩 rollout。"""
    if not _CORPUS.get('done') or not _state.get('day6'): return
    nxt = next((b for b in J1C_STEPS if b > step), None)
    if nxt is None: return
    keys = _R.get('state_keys') or {}; mykey = (keys.get(str(_state['route'])) or {}).get(str(nxt))
    if not mykey: return
    if _CORPUS.get('prep_key') != (nxt, mykey):
        _CORPUS['prep_key'] = (nxt, mykey); _CORPUS['prep_list'] = [r for r in _corpus_matches(str(nxt), mykey) if r not in ROUTES]
    todo = _CORPUS.get('prep_list') or []
    for rid in todo[:3]: _corpus_get(rid)
    _CORPUS['prep_list'] = todo[3:]


def _corpus_get(rid):
'''
assert old2 in s; s = s.replace(old2, new2, 1)
old3 = ("    corp = [rid for rid in (_CORPUS.get('by_key') or {}).get(str(step), {}).get(mykey, []) if rid not in cands]\n"
        "    if len(corp) < 30:                                                  # by_key 不足 30 再扫状态键(为别的步入库但本步键也相同的带)\n"
        "        for r, kk in keys.items():\n            rid = int(r)\n            if rid >= 10000 and rid not in cands and rid not in corp and (kk or {}).get(str(step)) == mykey: corp.append(rid)\n"
        "            if len(corp) >= 30: break\n"
        "    cands = cands + corp[:30]                                           # 语料带按需解压(value 里), 预算闸兜底\n")
new3 = ("    shops_now0 = list(((obs.get('town') or {}).get('unlocked_shops')) or [])\n"
        "    corp = _corpus_rank([rid for rid in _corpus_matches(str(step), mykey) if rid not in cands], shops_now0)\n"
        "    cands = cands + corp[:200]                                          # 店序前缀匹配优先;语料带按需解压(value 里), 预算闸兜底\n")
assert old3 in s; s = s.replace(old3, new3, 1)
# 3) 每步调用 _corpus_prep(在 J1C 判断之前)
old4 = "    if J1C and step in J1C_STEPS and _state.get('day6') and not _state.get('tom') and not _state.get('day27'):\n"
new4 = "    if J1C and _state.get('day6') and step not in J1C_STEPS:\n        try: _corpus_prep(step)\n        except Exception: pass\n" + old4
assert old4 in s; s = s.replace(old4, new4, 1)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('dev_vT7: J2b (prep + rank + cap 200)')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old5 = "'meta': {k: {'keys': t.get('keys') or {}, 'bank': t.get('bank')} for k, t in _cl['tapes'].items()}}"
new5 = "'meta': {k: {'keys': t.get('keys') or {}, 'bank': t.get('bank'), 'shops': t.get('shops')} for k, t in _cl['tapes'].items()}}"
assert old5 in t; t = t.replace(old5, new5); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: meta shops')
