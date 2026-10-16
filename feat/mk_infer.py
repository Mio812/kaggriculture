# 生成推理 agent:
#   vNE2_bc.py -> vNE4.py   283 维引擎特征, 窄菜单
#   vNE9_bc.py -> vNEA.py   283 维引擎特征, 宽菜单(wide_menu 开关继承)
#   vNB5_bc.py -> vNE5.py    49 维 vN22a 派生特征, 窄菜单(对照臂)
# 关键设计: 候选特征走【和训练完全同一段 _cf 代码】, 全局走各自 dumper 里同一段全局块
#   -> 训练/推理特征按构造同源, 堵死 package-stack-skew 那一族。
# ⛔ 0907 教训: 打分抛异常时【绝不允许静默退回规则 argmax】—— 那会伪造出两行与基线逐字节相同的假分。
#    现在: 维度断言 + 计数 + 立刻 stderr 打印 + 暴露 _NET_FALLBACKS 供上层断言。
import io, hashlib, ast

JOBS = [('/home/mio/kaggriculture/dev/vNE2_bc.py', '/home/mio/kaggriculture/dev/vNE4.py', 'eng'),
        ('/home/mio/kaggriculture/dev/vNE9_bc.py', '/home/mio/kaggriculture/dev/vNEA.py', 'eng'),
        ('/home/mio/kaggriculture/dev/vNB5_bc.py', '/home/mio/kaggriculture/dev/vNE5.py', 'old')]

HEAD = '''
# ---- 指针打分器(纯 numpy 两塔前向; 权重由 feat/export_net.py 从 .pt 导出) ----
_NET = {}
_NET_FALLBACKS = [0]
def _net_load():
    if _NET: return _NET
    import os, numpy as _np
    z = _np.load(os.environ['ENG_NET'])
    for k in ('g0W','g0b','g1W','g1b','c0W','c0b','h0W','h0b','h1W','h1b','gmu','gsd','cmu','csd'):
        _NET[k] = z[k].astype('float32')
    _NET['np'] = _np
    return _NET

_NK_ = ['WATER', 'HARVEST', 'PLANT', 'FEED', 'CARE', 'COLLECT', 'COLLECT_FERTILIZER',
        'FERTILIZE', 'DIG', 'BUILD', 'PLACE', 'plant', 'place', 'pickup', 'pickup_animal',
        'drop', 'MOVE', 'BUY_PRODUCT', 'SELL', 'pass']
_NO_ = ['', 'WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL',
        'FERTILIZER', 'COW', 'SHEEP', 'GOOSE', 'PLANT', 'WEED', 'PASTURE', 'COOP']
_NKI_ = {k: i for i, k in enumerate(_NK_)}
_NOI_ = {o: i for i, o in enumerate(_NO_)}
_NCW_ = len(_NK_) + len(_NO_) + 19          # = 56, 必须与 feat/collect.py 的 NC 一致

def _net_score(G, rows_c):
    """G: 全局特征(list)  rows_c: 每个候选的 _cf 22 元组。返回逐候选分数。"""
    m = _net_load(); np_ = m['np']
    if len(G) != m['gmu'].shape[0]:
        raise ValueError('全局维不匹配: agent 给 %d 维, 权重要 %d 维 —— 装错网了'
                         % (len(G), m['gmu'].shape[0]))
    if _NCW_ != m['c0W'].shape[0]:
        raise ValueError('候选维不匹配: agent 造 %d 维, 权重要 %d 维'
                         % (_NCW_, m['c0W'].shape[0]))
    n = len(rows_c)
    C = np_.zeros((n, _NCW_), dtype=np_.float32)
    nk = len(_NK_); nko = nk + len(_NO_)
    for i, c in enumerate(rows_c):
        C[i, _NKI_.get(c[0], nk - 1)] = 1.0
        o = c[7] if c[7] else c[1]
        C[i, nk + _NOI_.get(o, 0)] = 1.0
        C[i, nko:] = (c[2], c[3], c[4], c[5], c[6], c[8], c[9], c[10], c[11], c[12],
                      c[13], c[14], c[15], c[16], c[17], c[18], c[19], c[20], c[21])
    g = (np_.asarray(G, dtype=np_.float32) - m['gmu']) / m['gsd']
    gz = np_.maximum(0.0, np_.maximum(0.0, g @ m['g0W'] + m['g0b']) @ m['g1W'] + m['g1b'])
    C = (C - m['cmu']) / m['csd']
    cz = np_.maximum(0.0, C @ m['c0W'] + m['c0b'])
    # head 第一层是 Linear(256,256) 作用在 cat(gz, cz) 上; gz 那半整轮只算一次
    gpart = gz @ m['h0W'][:128] + m['h0b']
    u = np_.maximum(0.0, cz @ m['h0W'][128:] + gpart)
    return (u @ m['h1W'] + m['h1b'])[:, 0]

'''

NET_BLOCK = """        if best is None: break
        if _use_net and _bc_rows:
            try:
                _Gn = _NET_GLOBAL()
                _sv = _net_score(_Gn, [_cf_infer(a_, b_, c_) for a_, b_, c_ in _bc_rows])
                _j = int(_sv.argmax())
                best = (float(_sv[_j]), _bc_rows[_j][0], _bc_rows[_j][1])
            except Exception:
                # ⛔ 绝不静默: 退回规则 argmax 会伪造出与基线逐字节相同的假分
                import traceback as _tb, sys as _sys2
                _NET_FALLBACKS[0] += 1
                if _NET_FALLBACKS[0] <= 3:
                    _sys2.stderr.write('!! _net_score 失败, 第 %d 次(本步退回规则 argmax):\\n%s\\n'
                                       % (_NET_FALLBACKS[0], _tb.format_exc()))
                    _sys2.stderr.flush()
        _, ui, sel = best"""

for SRC, DST, gkind in JOBS:
    s = io.open(SRC, encoding='utf-8').read()
    s = s.replace('import math\n', 'import math\n' + HEAD, 1)

    # 准入行有窄/宽两种写法(mk_wide 改过), 两种都认
    admit = None
    for cand in ("                if o[0] <= 0 and not _P.get('wide_admit'): continue",
                 "                if o[0] <= 0 and not _P.get('wide_menu'): continue",
                 "                if o[0] <= 0: continue"):
        if s.count(cand) == 1:
            admit = cand
            break
    assert admit, ('anchor:admit', SRC)
    # best 赋值行有两种写法: 原版 / 带 w 标记(加宽候选不参与贪心)
    bestline = None
    for cand in ("                if o[0] > 0 and not o[3] and (best is None or o[0] > best[0]): best = (o[0], ui, o[2])",
                 "                if not o[3] and (best is None or o[0] > best[0]): best = (o[0], ui, o[2])",
                 "                if best is None or o[0] > best[0]: best = (o[0], ui, o[2])"):
        if s.count(cand) == 1:
            bestline = cand
            break
    assert bestline, ('anchor:best', SRC)
    sel_old = ("        for ui in free_units:\n"
               "            for o in unit_options(ui, inv_of[ui]):\n"
               + admit + "\n"
               "                if _bc_rows is not None: _bc_rows.append((ui, o[2], o[1]))\n"
               + bestline + "\n"
               "        if best is None: break\n"
               "        _, ui, sel = best")
    assert s.count(sel_old) == 1, ('anchor:select', SRC)
    sel_new = ("        _use_net = bool(_P.get('bc_mode'))\n"
               "        if _use_net and _bc_rows is None: _bc_rows = []\n"
               "        for ui in free_units:\n"
               "            for o in unit_options(ui, inv_of[ui]):\n"
               + admit + "\n"
               "                if _bc_rows is not None: _bc_rows.append((ui, o[2], o[1]))\n"
               + bestline + "\n"
               + NET_BLOCK)
    s = s.replace(sel_old, sel_new)

    # _cf / 全局块在 dump 分支里是局部的; 推理要用同一段代码 -> 提到本步作用域
    i_def = s.index("                    def _cf(_ui, _sel, _d):")
    if gkind == 'eng':
        i_end = s.index("                    _g = _EF.eng_global(obs,")
        gl = "    def _NET_GLOBAL():\n        return _EF.eng_global(obs, int(obs.get('player', 0)), _round)\n"
        body = s[i_def:i_end]
    else:
        i_end = s.index("                    _ch = next((_i for _i,(_a,_b,_c) in enumerate(_bc_rows)")
        j = s.index("                    _g = [day, hour, _round,")
        gblk = s[j:i_end]
        gl = ("    def _NET_GLOBAL():\n"
              + gblk.replace('\n' + ' ' * 20, '\n' + ' ' * 8).replace(' ' * 20 + '_g = [day', ' ' * 8 + '_g = [day', 1)
              + "        return _g\n")
        body = s[i_def:j]
    outer = body.replace('\n' + ' ' * 20, '\n' + ' ' * 4).replace('def _cf(', 'def _cf_infer(', 1)
    outer = ' ' * 4 + outer.lstrip()
    anchor3 = "    for _round in range(n_units):\n"
    assert s.count(anchor3) == 1, ('anchor:round', SRC)
    s = s.replace(anchor3, "    _tl = state['tiles']\n" + outer + gl + anchor3, 1)
    ast.parse(s)
    io.open(DST, 'w', encoding='utf-8').write(s)
    print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
