# Build /home/mio/kaggriculture/dev/vN21_drop.py = vN18c + 2 new knobs, BOTH DEFAULT OFF (byte-behaviour identical).
#   sell_ahead 0/1 : SELL quantity for keep==0 products also counts units standing on a shed access tile,
#                    because the engine runs unit actions BEFORE the market inside one step, so a DROP this
#                    turn is already in the shed when the order is quoted (kaggriculture.py L916-941).
#   drop_hv_n  99  : a unit carrying >= N units of MELON+STRAWBERRY drops at liq 1.0 (full carried value).
import io
src = io.open('/home/mio/kaggriculture/dev/vN18c.py', encoding='utf-8').read()
n = 0

a = "'chain_lock': 0, 'chain_min': 0.0}"
b = "'chain_lock': 0, 'chain_min': 0.0, 'sell_ahead': 0, 'drop_hv_n': 99}"
assert src.count(a) == 1; src = src.replace(a, b); n += 1

a = """    def sell_all(item, keep=0):
        have = shed.get(item, 0) - keep
        if have > 0:
            inv0 = mkinv.get(item, 10000)
            sells.append(['SELL', item, have]); est[0] += sum(_price(item, inv0 + q) for q in range(have))"""
b = """    _AHEAD = {}
    if _P['sell_ahead']:
        _uu = [tuple(me['farmer'])] + [tuple(h_) for h_ in me['hands']]
        for _ui in range(len(_uu)):
            if _uu[_ui] in SHED and _ui < len(invs):
                for _k, _v in (invs[_ui] or {}).items(): _AHEAD[_k] = _AHEAD.get(_k, 0) + _v
    def sell_all(item, keep=0):
        have = shed.get(item, 0) - keep
        _ah = _AHEAD.get(item, 0) if (_P['sell_ahead'] and keep == 0) else 0
        if have + _ah > 0:
            inv0 = mkinv.get(item, 10000)
            sells.append(['SELL', item, max(0, have) + _ah]); est[0] += sum(_price(item, inv0 + q) for q in range(max(0, have)))"""
assert src.count(a) == 1; src = src.replace(a, b); n += 1

a = "1.0 if (_last_chance and _reachable) else 0.0)\n            opts.append((cv * liq"
b = "1.0 if (_last_chance and _reachable) else 0.0, 1.0 if (inv_.get('MELON', 0) + inv_.get('STRAWBERRY', 0)) >= _P['drop_hv_n'] else 0.0)\n            opts.append((cv * liq"
assert src.count(a) == 1; src = src.replace(a, b); n += 1

src = ('# vN21_drop: vN18c + sell_ahead / drop_hv_n (both OFF by default => behaviour-identical to vN18c).\n' + src)
io.open('/home/mio/kaggriculture/dev/vN21_drop.py', 'w', encoding='utf-8').write(src)
print('patched', n)
