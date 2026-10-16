# --tv 2: 截断处也给代理对手记终值 = 其模型流剩余卖出量 × 现价 × 0.6(修 h168+tv+diff 在 1530000 翻负的偏差)
import io
p = '/mnt/d/kaggle/kaggriculture/tools_win/planner_proto2.py'
s = io.open(p, encoding='utf-8').read()
if '_opp_terminal_value' in s:
    print('tv2 已存在'); raise SystemExit
helper = '''
def _opp_terminal_value(ob, opp_stream, t_from, t0, level):
    # 代理对手的终值: 截断后它按模型流还会卖出的量, 按现价折 0.6 计入(与我方终值同口径)
    pr = (ob.get('market') or {}).get('prices') or {}; v = 0.0
    for t in range(t_from, 719):
        mk = opp_stream[t - t0] if mode_online_stream(opp_stream) else opp_stream[t]
        for od in mk:
            if isinstance(od, (list, tuple)) and len(od) > 2 and str(od[0]).upper() == 'SELL' and str(od[1]) in pr and isinstance(od[2], (int, float)):
                v += od[2] * level * float(pr[str(od[1])]) * 0.6
    return v
'''
anchor = 'def rollout_candidate('
assert s.count(anchor) == 1
s = s.replace(anchor, helper + '\n' + anchor)
old = """    tv = _terminal_value(ob) if (TV and t_end < 719) else 0.0
    if want_all: return ((f[0]['money'] + tv - f[1]['money']) if OBJ in ('diff', 'pwin') else f[0]['money'] + tv), day_acts, all_acts"""
new = """    tv = _terminal_value(ob) if (TV and t_end < 719) else 0.0
    otv = _opp_terminal_value(ob, opp_stream, t_end, t0, level) if (TV >= 2 and t_end < 719 and OBJ in ('diff', 'pwin')) else 0.0
    if want_all: return ((f[0]['money'] + tv - f[1]['money'] - otv) if OBJ in ('diff', 'pwin') else f[0]['money'] + tv), day_acts, all_acts"""
assert s.count(old) == 1; s = s.replace(old, new)
old = """    return (f[0]['money'] + tv - f[1]['money']) if OBJ in ('diff', 'pwin') else f[0]['money'] + tv, day_acts"""
new = """    return (f[0]['money'] + tv - f[1]['money'] - otv) if OBJ in ('diff', 'pwin') else f[0]['money'] + tv, day_acts"""
assert s.count(old) == 1; s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8').write(s)
print('added --tv 2 (opponent terminal value)')
