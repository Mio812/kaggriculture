# 生成 dev/vN25a.py = dev/vN22a.py + 计划驱动卖单钩子(MPC_DESIGN 分步 ②)。
# 只做三处字符串替换, 每处 assert 恰好命中一次; plan_file 为空时新旧代码路径逐字相同。
import hashlib, os, sys

SRC = '/home/mio/kaggriculture/dev/vN22a.py'
DST = '/home/mio/kaggriculture/dev/vN25a.py'
SRC_MD5 = 'a7356c543a72b9022ef2365c84a598a3'

s = open(SRC, encoding='utf-8').read()
assert hashlib.md5(s.encode('utf-8')).hexdigest() == SRC_MD5, '父版本 vN22a.py 变了, 停'


def sub1(text, old, new, tag):
    n = text.count(old)
    assert n == 1, '锚点 %s 命中 %d 次(要求 1)' % (tag, n)
    return text.replace(old, new)


# ---- 1. 文件头注释 ----
old = "# vN13a: vN12u 行为不动的三层重构"
new = ("# vN25a: vN22a + 计划驱动卖单钩子(MPC_DESIGN 分步 ②)。_P['plan_file'] 为空(默认)时与 vN22a 逐步逐动作恒等;\n"
       "#        指向一份 mpc_lab/plan_schema.md 的 JSON 时, 6 产品 + FERTILIZER + WHEAT 的逐小时卖单改由计划出单(其余一切不动)。\n"
       "# vN13a: vN12u 行为不动的三层重构")
s = sub1(s, old, new, 'header')

# ---- 2. _P 增两个旋钮 ----
old = "'chain_lock': 0, 'chain_min': 0.0}"
new = "'chain_lock': 0, 'chain_min': 0.0, 'plan_file': '', 'plan_sell_mode': 0}"
s = sub1(s, old, new, '_P')

# ---- 3. 计划加载器(模块级, 插在 _DBG 之后) ----
old = "_DBG = set((_os.environ.get('DISPATCH_DEBUG') or '').split(',')) - {''}\n"
new = old + '''
# ============================================================================
# MPC 计划层(外环 LP -> 内环执行器的唯一接口; 格式见 mpc_lab/plan_schema.md)
# plan_file 为空 => _plan_for 返回 None => 卖单走原 vN22a 分支, 行为逐字不变。
# ============================================================================
_PLANC = {'path': None, 'days': None, 'warned': False}
# 计划执行台账(只在计划分支里写; plan_file 为空时永远是初值, 不影响恒等)
_PLANSTAT = {'ask': 0, 'got': 0, 'short_hours': 0, 'short_units': 0, 'hours': 0, 'by_item': {}}

def _load_plan(path):
    if _PLANC['path'] == path: return _PLANC['days']
    days = None
    try:
        import json as _json
        d = _json.load(open(path, encoding='utf-8'))
        days = {}
        for e in (d.get('days') or []):
            days[int(e['day'])] = dict(e.get('sell') or {})
    except Exception as _e:
        days = None
        if not _PLANC['warned']:
            import sys as _sys
            print('[MPC] 计划文件读取失败 %r: %r -> 回退 vN22a 卖单' % (path, _e), file=_sys.stderr)
            _PLANC['warned'] = True
    _PLANC['path'] = path; _PLANC['days'] = days
    return days

def _plan_for(P, day):
    path = P.get('plan_file') or _os.environ.get('PLAN_FILE') or ''
    if not path: return None
    days = _load_plan(path)
    if days is None: return None
    return days.get(int(day), {})

def _plan_hour_qty(dsell, item, hour, avail, mode):
    """该 item 在本小时按计划应下的件数(尚未按库存/保护量截断; 'all' 直接给 avail)。"""
    tot = 0
    for w in (dsell.get(item) or []):
        try:
            h0 = int(w[0]); h1 = int(w[1]); q = w[2]
        except Exception:
            continue
        if h0 > h1 or not (h0 <= hour <= h1): continue
        if isinstance(q, str):
            tot += max(0, int(avail)); continue
        q = int(q)
        if q <= 0: continue
        if int(mode) == 0:
            if hour == h0: tot += q
        else:
            n = h1 - h0 + 1; k = hour - h0
            tot += (q * (k + 1)) // n - (q * k) // n
    return tot
'''
s = sub1(s, old, new, 'loader')

# ---- 4. 卖单块(原 424-432 行) ----
old = """        if _sell_now:
            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO'):
                if _P['sell_roll_mode']:
                    q_ = _rollout_qty(it, shed.get(it, 0))
                    if q_ > 0: sell_all(it, shed.get(it, 0) - q_)
                elif not _hold(it): sell_all(it)
            sell_all('FERTILIZER', fert_keep)
        sw = shed.get('WHEAT', 0) - feed_keep - 2                            # 滞回 +2"""
new = """        _SPLAN = _plan_for(_P, day)          # MPC: None => 下面走原 vN22a 分支(逐字不变)
        if _SPLAN is not None:
            # 计划驱动卖单: 8 个品类各自按窗口出单; 无窗口 = 不卖(持货)。fert_keep/feed_keep 仍是硬地板。
            def sell_qty(item, q, keep=0):
                have = min(int(q), shed.get(item, 0) - int(keep))
                if have > 0:
                    inv0 = mkinv.get(item, 10000)
                    sells.append(['SELL', item, have]); est[0] += sum(_price(item, inv0 + z) for z in range(have))
            _keepof = {'FERTILIZER': fert_keep, 'WHEAT': feed_keep}
            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO', 'FERTILIZER', 'WHEAT'):
                _kp = _keepof.get(it, 0)
                _av = max(0, shed.get(it, 0) - _kp)
                _q = _plan_hour_qty(_SPLAN, it, hour, _av, _P['plan_sell_mode'])
                if _q > 0:
                    _st = _PLANSTAT; _st['hours'] += 1; _st['ask'] += _q; _st['got'] += min(_q, _av)
                    _bi = _st['by_item'].setdefault(it, [0, 0, 0])      # [ask, got, short_hours]
                    _bi[0] += _q; _bi[1] += min(_q, _av)
                    if _q > _av:
                        _st['short_hours'] += 1; _st['short_units'] += _q - _av; _bi[2] += 1
                    sell_qty(it, _q, _kp)
        elif _sell_now:
            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO'):
                if _P['sell_roll_mode']:
                    q_ = _rollout_qty(it, shed.get(it, 0))
                    if q_ > 0: sell_all(it, shed.get(it, 0) - q_)
                elif not _hold(it): sell_all(it)
            sell_all('FERTILIZER', fert_keep)
        sw = (0 if _SPLAN is not None else shed.get('WHEAT', 0) - feed_keep - 2)   # 滞回 +2"""
s = sub1(s, old, new, 'sellblock')

open(DST, 'w', encoding='utf-8').write(s)
print('wrote %s  %d bytes  md5=%s' % (DST, len(s.encode('utf-8')), hashlib.md5(s.encode('utf-8')).hexdigest()))
import py_compile
py_compile.compile(DST, doraise=True)
print('py_compile OK')
