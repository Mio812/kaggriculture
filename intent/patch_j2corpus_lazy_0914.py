# -*- coding: utf-8 -*-
# 0914 Track 2 v2 修正:整库 json.loads 35 MB 在 step 120 花 5.4 s(超 1 s 软限)⇒ 改成「索引常驻 + 每条录带按需解压」:
#   打包器嵌 _CORPUS_INDEX(zlib+b64 小 JSON: from / by_key / meta{keys,bank})与 _CORPUS_TAPES(dict: 录带键 → zlib+b64 后缀 JSON);
#   _corpus_load 只解索引(注册 rid / state_keys);_corpus_get(rid) 在再选时按需解压 ≤30 条并注册进 ROUTES。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
i = s.index("_CORPUS_B64 = ''\n_CORPUS = {}\n"); j = s.index("\n\n\n", i)
new = '''_CORPUS_B64 = ''
_CORPUS_INDEX = ''
_CORPUS_TAPES = {}
_CORPUS = {}


def _corpus_load():
    """只解索引:注册语料续带 id(≥10000)、它们的 216/288/360 键与 by_key;动作按需解压(_corpus_get)。失败静默。"""
    if _CORPUS.get('done'): return
    _CORPUS['done'] = True
    try:
        import zlib as _z, base64 as _b
        if _CORPUS_INDEX: L = json.loads(_z.decompress(_b.b64decode(_CORPUS_INDEX)).decode('utf-8')); tapes_src = None
        elif CORPUS_LIB:
            L0 = json.load(open(CORPUS_LIB)); L = {'from': L0.get('from', 216), 'by_key': L0['by_key'], 'meta': {k: {'keys': t.get('keys') or {}, 'bank': t.get('bank')} for k, t in L0['tapes'].items()}}; tapes_src = {k: t['suffix'] for k, t in L0['tapes'].items()}
        else: return
        _CORPUS['from'] = int(L.get('from', 216)); ids = {}
        for i, (k, m) in enumerate(L['meta'].items()):
            rid = 10000 + i; ids[k] = rid; NOSWITCH.add(rid)
            (_R.setdefault('state_keys', {}))[str(rid)] = dict(m.get('keys') or {})
        _CORPUS['ids'] = ids; _CORPUS['key_of'] = {v: k for k, v in ids.items()}; _CORPUS['src'] = tapes_src
        _CORPUS['by_key'] = {b: {key: [ids[k] for k in ks if k in ids] for key, ks in d.items()} for b, d in L['by_key'].items()}
    except Exception:
        _CORPUS['by_key'] = {}


def _corpus_get(rid):
    """按需把语料续带 rid 的动作装进 ROUTES(前 from 步填 PASS)。"""
    if rid in ROUTES: return True
    try:
        import zlib as _z, base64 as _b
        k = _CORPUS['key_of'][rid]
        if _CORPUS.get('src') is not None: suf = _CORPUS['src'][k]
        else: suf = json.loads(_z.decompress(_b.b64decode(_CORPUS_TAPES[k])).decode('utf-8'))
        ROUTES[rid] = [PASS] * _CORPUS['from'] + list(suf); return True
    except Exception:
        return False'''
s = s[:i] + new + s[j:]
old3 = "    for rid in (_CORPUS.get('by_key') or {}).get(str(step), {}).get(mykey, []):\n        if rid in ROUTES and rid not in cands: cands.append(rid)\n"
new3 = "    for rid in (_CORPUS.get('by_key') or {}).get(str(step), {}).get(mykey, []):\n        if rid not in cands and _corpus_get(rid): cands.append(rid)\n"
assert old3 in s; s = s.replace(old3, new3, 1)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('dev_vT7: lazy corpus')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
i2 = t.index("    elif ln.startswith(\"_CORPUS_B64 = ''\") and flags.get('CORPUS_LIB'):\n"); j2 = t.index("    elif ln.startswith(\"J1C = os.environ.get('VT7_J1C'\"):\n")
new4 = ("    elif ln.startswith(\"_CORPUS_INDEX = ''\") and flags.get('CORPUS_LIB'):\n"
        "        _cl = json.load(open(flags['CORPUS_LIB'])); _idx = {'from': _cl.get('from', 216), 'by_key': _cl['by_key'], 'meta': {k: {'keys': t.get('keys') or {}, 'bank': t.get('bank')} for k, t in _cl['tapes'].items()}}\n"
        "        out.append('_CORPUS_INDEX = %r   # 语料状态键续带库索引 %d 条(来源见 source 字段)' % (base64.b64encode(zlib.compress(json.dumps(_idx, separators=(',', ':')).encode('utf-8'), 9)).decode('ascii'), len(_cl['tapes'])))\n"
        "    elif ln.startswith(\"_CORPUS_TAPES = {}\") and flags.get('CORPUS_LIB'):\n"
        "        _cl = json.load(open(flags['CORPUS_LIB']))\n"
        "        out.append('_CORPUS_TAPES = %r' % {k: base64.b64encode(zlib.compress(json.dumps(t['suffix'], separators=(',', ':')).encode('utf-8'), 9)).decode('ascii') for k, t in _cl['tapes'].items()})\n")
t = t[:i2] + new4 + t[j2:]
ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: lazy corpus blobs')
