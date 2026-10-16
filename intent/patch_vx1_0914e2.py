# -*- coding: utf-8 -*-
# 0914e part 2:在 agent() 的 h0 分支接入 观测对手供给 + 重解;记录当日卖单。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old1 = """    if hour == 0 or S.get('day') != day:
        S['leftover'] = sum(len(q) for q in (S.get('queues') or {}).values())
        try:
            orders = compile_day(obs, day)
"""
new1 = """    if hour == 0 or S.get('day') != day:
        S['leftover'] = sum(len(q) for q in (S.get('queues') or {}).values())
        if REPLAN:
            try:
                _observe_opp(obs, day)
            except Exception:
                if os.environ.get('VX_RAISE'):
                    raise
            _maybe_replan(obs, day)
        try:
            orders = compile_day(obs, day)
"""
assert old1 in s; s = s.replace(old1, new1)
old2 = """    if len(out) < 10:
        out += _sells(obs, day, hour)[:10 - len(out)]
"""
new2 = """    if len(out) < 10:
        out += _sells(obs, day, hour)[:10 - len(out)]
    if REPLAN:
        _note_sells(out)
"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK (part 2)')
