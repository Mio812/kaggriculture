# 由 vNE3_bc.py 生成 vNE6_bc.py: 老师动作【映射不进我方候选集】时, 把它记下来。
# 目的: 把 24.4% 的缺口拆成「缺哪些动作」, 这是基座表达能力的直接测量。
import io, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vNE3_bc.py'
DST = '/home/mio/kaggriculture/dev/vNE6_bc.py'
s = io.open(SRC, encoding='utf-8').read()

old = """                    if _ch >= 0:
                        with open(_BCF, 'a') as _fh:"""
new = """                    if _ch < 0 and _T.get('ops') is not None:
                        # 记下这一轮【自由单位】各自的老师动作 + 我方菜单里为该单位提供了哪些动作种类
                        import os as _os3
                        _mf = _os3.environ.get('BC_MISS')
                        if _mf:
                            _fu = sorted(set(_a for _a, _b, _c in _bc_rows))
                            _rec = []
                            for _uu in _fu:
                                if _uu >= len(_T['ops']): continue
                                _to = _T['ops'][_uu]
                                if not _to: continue
                                _mine = sorted(set((tasks[_b[1]]['kind'] if _b[0] == 'task' else _b[0])
                                                   for _a, _b, _c in _bc_rows if _a == _uu))
                                _rec.append([_to[0], (_to[1] if len(_to) > 1 else ''), _mine])
                            if _rec:
                                with open(_mf, 'a') as _mh:
                                    _mh.write(_js.dumps({'d': day, 'h': hour, 'miss': _rec}) + chr(10))
                    if _ch >= 0:
                        with open(_BCF, 'a') as _fh:"""
assert s.count(old) == 1, 'anchor'
s = s.replace(old, new)
ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
