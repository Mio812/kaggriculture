# 修法 B(解码端): 治多重度偏置, 不动训练。
# 机制: softmax 在候选集上做, 每行只有 1 个正样本 => WATER 的 50 个槽把 14% 的总概率摊成每格 0.28%,
#       而 PASS 是恒定特征的单槽, 能精确拟合到 4.2% => argmax 必选 PASS。
#       病在【argmax over 候选 ≠ argmax over 动作类型】。
# _P['mult_fix']:
#   0 = 不改(裸 argmax)
#   1 = logit + log(N_k)   —— N_k = 该动作类型在本轮候选里的槽位数; 等价于按类型总概率排序的平滑版
#   2 = 两段解码           —— 先按【类型总概率】选类型, 再在该类型内选最高分的槽
import io, hashlib, ast

OLD = """                _Gn = _NET_GLOBAL()
                _sv = _net_score(_Gn, [_cf_infer(a_, b_, c_) for a_, b_, c_ in _bc_rows])
                _j = int(_sv.argmax())"""
NEW = """                _Gn = _NET_GLOBAL()
                _sv = _net_score(_Gn, [_cf_infer(a_, b_, c_) for a_, b_, c_ in _bc_rows])
                _mf = int(_P.get('mult_fix', 0) or 0)
                if _mf:
                    import numpy as _np3, math as _m3
                    _ty = [(tasks[_b3[1]]['kind'] if _b3[0] == 'task' else _b3[0]) for _a3, _b3, _c3 in _bc_rows]
                    _cnt = {}
                    for _t3 in _ty: _cnt[_t3] = _cnt.get(_t3, 0) + 1
                    if _mf == 1:
                        _sv = _sv + _np3.array([_m3.log(_cnt[_t3]) for _t3 in _ty], dtype=_sv.dtype)
                        _j = int(_sv.argmax())
                    else:
                        _p3 = _np3.exp(_sv - _sv.max()); _p3 /= _p3.sum()
                        _agg = {}
                        for _i3, _t3 in enumerate(_ty): _agg[_t3] = _agg.get(_t3, 0.0) + float(_p3[_i3])
                        _bt = max(_agg, key=_agg.get)
                        _j = max((_i3 for _i3, _t3 in enumerate(_ty) if _t3 == _bt), key=lambda _i4: _sv[_i4])
                else:
                    _j = int(_sv.argmax())"""

for DST in ('/home/mio/kaggriculture/dev/vNE4.py', '/home/mio/kaggriculture/dev/vNEA.py',
            '/home/mio/kaggriculture/dev/vNE5.py'):
    s = io.open(DST, encoding='utf-8').read()
    assert s.count(OLD) == 1, ('anchor', DST)
    s = s.replace(OLD, NEW)
    assert s.count("'chain_min': 0.0") == 1
    s = s.replace("'chain_min': 0.0", "'chain_min': 0.0, 'mult_fix': 0", 1)
    ast.parse(s)
    io.open(DST, 'w', encoding='utf-8').write(s)
    print('%s  md5=%s  加 mult_fix 旋钮' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
