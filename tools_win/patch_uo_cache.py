# 给 vN18a 加 unit_options 的步内缓存(精确保持): 任务循环的估值只随 (单位, 背包) 变, 逐轮变化的只有 tasks[ti]['taken'] 与 BUILD 的 claimed。
# 缓存「未过滤」的任务选项(含 ti/tile/d/score), 取用时按 taken 过滤、BUILD 项现算、尾部选项照旧 => 与原式同序同值。产物 vN18b.py。
import io, re, hashlib
src = io.open('/home/mio/kaggriculture/dev/vN18a.py', encoding='utf-8').read()
old = src[src.index('    def unit_options(ui, inv_):'):src.index("        sh = shed_near(u); ds = dist(u, sh)\n        # 仓位任务(单位专属)")]
new = '''    _UO = {}   # 步内缓存: (ui, 背包键) -> [(sc, d, ti, tile, is_build)], 不含 taken 过滤
    def unit_options(ui, inv_):
        u = units[ui]; opts = []
        cw = _V['walk']; cwk = _V['walk'] / 20.0   # 每步折价系数(1 步 ≈ 一个动作机会)
        def _score(x, d, tile):
            _same = bool(_LAST.get(ui) and _LAST[ui][1] == tile)
            bonus = _V['stick'] if _same else 0.0   # 同一格连做(喂→照料→收肥), 不限种类
            _sc = (x['val'] + bonus) * (_P['stick_mult'] if _same else 1.0) * (_P['adj_k'] if d == 1 else 1.0) * _zf(ui, tile) / (1.0 + cwk * d)
            if _W:
                _f = (1.0 if _same else 0.0, 1.0 if d == 0 else 0.0, 1.0 if d == 1 else 0.0, min(d, 8) / 8.0,
                      min(x['val'], 1200.0) / 1200.0, 1.0 if x['kind'] in ('FEED', 'CARE', 'COLLECT_FERTILIZER') else 0.0,
                      1.0 if x['kind'] in ('WATER', 'FERTILIZE') else 0.0, hour / 23.0)
                _m = 1.0
                for _wi, _fv in zip(_W, _f): _m *= (1.0 + _wi * _fv)
                _sc *= _m
            return _sc
        key = (ui, tuple(sorted(inv_.items())))
        base = _UO.get(key)
        if base is None:
            base = []
            for ti, x in enumerate(tasks):
                if x['need'] == 'WHEAT' and inv_.get('WHEAT', 0) <= 0: continue
                if x['need'] == 'FERT' and inv_.get('FERTILIZER', 0) <= 0: continue
                if x['kind'] == 'BUILD':
                    base.append((None, None, ti, None, True)); continue
                tile = x['tile']; d = dist(u, tile)
                if _P['reach_gate'] and d > 23 - hour: continue   # 今天走不到
                base.append((_score(x, d, tile), d, ti, tile, False))
            _UO[key] = base
        for _sc, d, ti, tile, isb in base:
            x = tasks[ti]
            if x.get('taken'): continue
            if isb:
                cands = [c for c in free_slots[x['pool']] if c not in claimed]
                if not cands: continue
                tile = cands[0]; d = dist(u, tile)
                if _P['reach_gate'] and d > 23 - hour: continue
                _sc = _score(x, d, tile)
            opts.append((_sc, d, ('task', ti, tile)))
'''
assert src.count(old) == 1
out = src.replace(old, new)
io.open('/home/mio/kaggriculture/dev/vN18b.py', 'w', encoding='utf-8').write(out)
print('vN18b.py written, md5', hashlib.md5(out.encode()).hexdigest()[:12])
