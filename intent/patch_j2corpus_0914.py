# -*- coding: utf-8 -*-
# 0914 Track 2 v2 线上接入:语料状态键续带库(index/corpus_lib_0914.json)进 J1C 再选候选。
#   dev 态:VT7_CORPUS_LIB=<path> 惰性加载;打包态:打包器 CORPUS_LIB=<path> 内嵌 zlib+b64 为 _CORPUS_B64, 同样惰性解压(step ≥100 暖机时)。
#   语料带注册为 ROUTES[10000+i](前 216 步填 PASS, 只从 216 起被播放), 入 NOSWITCH, 其 216/288/360 键并入 state_keys ⇒ 切过去之后 288/360 仍能按键再选。
#   离线仪器: T0=216 J1@路线 +3,859 → J1@全 +10,992(神谕 +12,908);T0=288 −4,573 → +2,011。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
assert 'VT7_CORPUS_LIB' not in s
old = "J1C = os.environ.get('VT7_J1C', '0') == '1'\n"
new = '''J1C = os.environ.get('VT7_J1C', '0') == '1'
CORPUS_LIB = os.environ.get('VT7_CORPUS_LIB', '')                 # Track 2 v2(0914):语料状态键续带库路径(打包后为内嵌 _CORPUS_B64)
_CORPUS_B64 = ''
_CORPUS = {}


def _corpus_load():
    """一次性把语料续带库并入 ROUTES / NOSWITCH / state_keys(id ≥ 10000);失败静默。"""
    if _CORPUS.get('done'): return
    _CORPUS['done'] = True
    try:
        import zlib as _z, base64 as _b
        if _CORPUS_B64: L = json.loads(_z.decompress(_b.b64decode(_CORPUS_B64)).decode('utf-8'))
        elif CORPUS_LIB: L = json.load(open(CORPUS_LIB))
        else: return
        frm = int(L.get('from', 216)); ids = {}
        for i, (k, t) in enumerate(L['tapes'].items()):
            rid = 10000 + i; ids[k] = rid
            ROUTES[rid] = [PASS] * frm + list(t['suffix'])
            NOSWITCH.add(rid)
            (_R.setdefault('state_keys', {}))[str(rid)] = dict(t.get('keys') or {})
        _CORPUS['by_key'] = {b: {key: [ids[k] for k in ks if k in ids] for key, ks in d.items()} for b, d in L['by_key'].items()}
        _CORPUS['n'] = len(ids)
    except Exception:
        _CORPUS['by_key'] = {}
'''
assert old in s; s = s.replace(old, new, 1)
# 暖机时加载(step 100-143 已有 _j1_warm)
old2 = "    if J1 and 100 <= step < 144 and not _state.get('day6'):\n        try: _j1_warm(step)\n        except Exception: pass\n"
new2 = ("    if J1 and 100 <= step < 144 and not _state.get('day6'):\n        try: _j1_warm(step)\n        except Exception: pass\n"
        "    if J1C and step == 120:\n        try: _corpus_load()\n        except Exception: pass\n")
assert old2 in s; s = s.replace(old2, new2, 1)
# 再选候选加入语料带
old3 = "    cands = [int(r) for r in keys if (keys[r] or {}).get(str(step)) == mykey and int(r) in ROUTES]\n"
new3 = ("    cands = [int(r) for r in keys if (keys[r] or {}).get(str(step)) == mykey and int(r) in ROUTES]\n"
        "    if not _CORPUS.get('done'):\n        try: _corpus_load()\n        except Exception: pass\n"
        "    for rid in (_CORPUS.get('by_key') or {}).get(str(step), {}).get(mykey, []):\n        if rid in ROUTES and rid not in cands: cands.append(rid)\n")
assert old3 in s; s = s.replace(old3, new3, 1)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('dev_vT7: corpus lib hooked into J1C')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old4 = "    elif ln.startswith(\"J1C = os.environ.get('VT7_J1C'\"):\n"
new4 = ("    elif ln.startswith(\"CORPUS_LIB = os.environ.get('VT7_CORPUS_LIB'\"):\n        out.append(\"CORPUS_LIB = ''\")\n"
        "    elif ln.startswith(\"_CORPUS_B64 = ''\") and flags.get('CORPUS_LIB'):\n"
        "        _cl = json.load(open(flags['CORPUS_LIB'])); _blob = base64.b64encode(zlib.compress(json.dumps(_cl, separators=(',', ':')).encode('utf-8'), 9)).decode('ascii')\n"
        "        out.append('_CORPUS_B64 = %r   # 语料状态键续带库 %d 条(来源见 source 字段)' % (_blob, len(_cl['tapes'])))\n" + old4)
assert old4 in t; t = t.replace(old4, new4); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: CORPUS_LIB')
