# -*- coding: utf-8 -*-
# kglite (0914 J0): ctypes wrapper over kg_capi.so (bit-exact Kaggriculture engine) for in-submission rollouts.
#   Loader chain: KG_CAPI_SO env → local build → embedded base64 .so (_B64_SO) → compile embedded sources (_SRC) with g++ → None.
#   Encoders mirror kagsim's conv_unit/conv_order/conv_action exactly (so a tape rolled here == kagsim.run_episode).
import os, sys, ctypes, base64, tempfile, subprocess, array, shutil

OPI = {'PASS': 0, 'NORTH': 1, 'SOUTH': 2, 'EAST': 3, 'WEST': 4, 'PICKUP': 5, 'DROP': 6, 'PLACE': 7, 'PLANT': 8, 'WATER': 9, 'HARVEST': 10, 'FERTILIZE': 11, 'DIG': 12,
       'BUILD_COOP': 13, 'BUILD_PASTURE': 14, 'FEED': 15, 'COLLECT_FERTILIZER': 16, 'CARE': 17}
ITI = {'WHEAT': 0, 'CARROT': 1, 'TOMATO': 2, 'STRAWBERRY': 3, 'MELON': 4, 'EGG': 5, 'MILK': 6, 'WOOL': 7, 'FERTILIZER': 8, 'GOOSE': 9, 'COW': 10, 'SHEEP': 11}
ITEM_NAMES = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER', 'GOOSE', 'COW', 'SHEEP']
MOPI = {'HIRE': 1, 'BUY_LAND': 2, 'BUY_SEED': 3, 'BUY_PRODUCT': 4, 'BUY_ANIMAL': 5, 'SELL': 6}
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
KIND = {'EMPTY': 0, 'LOCKED': 1, 'WEED': 2, 'COOP': 3, 'PASTURE': 4, 'PLANT': 5}
_B64_SO = ''      # packer fills: base64 of kg_capi.so built with -static-libstdc++ -static-libgcc
_SRC = {}         # packer fills: {'sim.hpp': ..., 'pyrandom.hpp': ..., 'kg_capi.cpp': ...}
_LIB = None; _CONST = None; _LOAD_LOG = []


def _try_load(path):
    try:
        lib = ctypes.CDLL(path)
        lib.kg_const.restype = ctypes.c_int; lib.kg_const.argtypes = [ctypes.c_int]
        lib.kg_new.restype = ctypes.c_void_p; lib.kg_new.argtypes = [ctypes.c_uint64, ctypes.c_int]
        lib.kg_free.argtypes = [ctypes.c_void_p]
        lib.kg_step_count.restype = ctypes.c_int; lib.kg_step_count.argtypes = [ctypes.c_void_p]
        lib.kg_done.restype = ctypes.c_int; lib.kg_done.argtypes = [ctypes.c_void_p]
        lib.kg_money.restype = ctypes.c_double; lib.kg_money.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.kg_step.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        lib.kg_rollout.restype = ctypes.c_int; lib.kg_rollout.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        lib.kg_set_shop_schedule.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.kg_set_fixed_shops.argtypes = [ctypes.c_int]
        lib.kg_observe.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        lib.kg_set_state.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64]
        lib.kg_telemetry.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        try:
            lib.kg_set_exo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]; lib.kg_clear_exo.argtypes = [ctypes.c_void_p]; lib.kg_exo_stats.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        except Exception: pass
        c = {k: lib.kg_const(i) for i, k in enumerate(('REC', 'MAXU', 'MAXO', 'STATE_LEN', 'FLEN', 'OP_INVALID', 'N_ITEMS', 'N_CROPS', 'NT', 'INVP', 'FBASE'))}
        if c['REC'] <= 0: raise RuntimeError('bad const')
        return lib, c
    except Exception as e:
        _LOAD_LOG.append('%s: %s' % (path, e)); return None, None


def load():
    """Return (lib, consts) or (None, None). Idempotent."""
    global _LIB, _CONST
    if _LIB is not None: return _LIB, _CONST
    force = os.environ.get('KGLITE_FORCE_COMPILE') == '1'
    cands = []
    if os.environ.get('KG_CAPI_SO') and not force: cands.append(os.environ['KG_CAPI_SO'])
    here = os.path.dirname(os.path.abspath(__file__))
    cands += [os.path.join(here, 'kg_capi.so'), '/home/mio/kaggriculture/engine_build/kg_capi.so']
    for p in ([] if force else cands):
        if os.path.exists(p):
            lib, c = _try_load(p)
            if lib: _LIB, _CONST = lib, c; return lib, c
    tmp = tempfile.mkdtemp(prefix='kglite_')
    if _B64_SO and not force:
        p = os.path.join(tmp, 'kg_capi.so')
        try:
            open(p, 'wb').write(base64.b64decode(_B64_SO)); os.chmod(p, 0o755)
            lib, c = _try_load(p)
            if lib: _LIB, _CONST = lib, c; return lib, c
        except Exception as e: _LOAD_LOG.append('embedded so: %s' % e)
    if _SRC and shutil.which('g++'):
        try:
            for k, v in _SRC.items(): open(os.path.join(tmp, k), 'w').write(v)
            p = os.path.join(tmp, 'kg_capi_built.so')
            r = subprocess.run(['g++', '-O2', '-std=c++17', '-fPIC', '-shared', '-I', tmp, os.path.join(tmp, 'kg_capi.cpp'), '-o', p], capture_output=True, text=True, timeout=240)
            if r.returncode == 0:
                lib, c = _try_load(p)
                if lib: _LIB, _CONST = lib, c; return lib, c
            else: _LOAD_LOG.append('g++: ' + r.stderr[-400:])
        except Exception as e: _LOAD_LOG.append('compile: %s' % e)
    return None, None


def _to_int(x):
    try: return int(x)
    except Exception:
        try: return int(float(str(x).strip()))
        except Exception: raise ValueError


def encode_tape(actions, n_steps, consts):
    """list of {farmer,hands,market} (missing → PASS) → array('i') of n_steps*REC ints, mirroring kagsim conv_action."""
    REC, MAXU, MAXO, OPINV = consts['REC'], consts['MAXU'], consts['MAXO'], consts['OP_INVALID']
    out = array.array('i', bytes(4 * REC * n_steps)); base = 0
    for t in range(n_steps):
        a = actions[t] if t < len(actions) and isinstance(actions[t], dict) else None
        if a is None:
            out[base] = 1; base += REC; continue          # PASS action: n_units 1, farmer op 0 arg 0 n 0? (engine default n=1)
        units = [a.get('farmer')] + list(a.get('hands') or [])[:MAXU - 1]
        out[base] = len(units)
        for u, h in enumerate(units):
            op, arg, n = 0, 0, 1
            if isinstance(h, list) and h:
                op = OPI.get(str(h[0]), OPINV)
                if len(h) >= 2 and isinstance(h[1], str): arg = ITI.get(h[1], 255)
                if len(h) >= 3:
                    try: n = _to_int(h[2])
                    except ValueError: n = 1
            out[base + 1 + 3 * u] = op; out[base + 2 + 3 * u] = arg; out[base + 3 + 3 * u] = n
        k = 0; ob = base + 2 + 3 * MAXU
        for m in (a.get('market') or []):
            if k >= MAXO: break
            if not isinstance(m, list) or not m: continue
            mop = MOPI.get(str(m[0]))
            if mop is None: continue
            if mop in (1, 2): item, n = 0, 1
            else:
                if len(m) < 3: continue
                item = ITI.get(str(m[1]), 255)
                try: n = _to_int(m[2])
                except ValueError: continue
                if n == 0: continue
            out[ob + 3 * k] = mop; out[ob + 3 * k + 1] = item; out[ob + 3 * k + 2] = n; k += 1
        out[base + 1 + 3 * MAXU] = k
        base += REC
    return out


def _ptr(arr): return arr.buffer_info()[0]


def encode_state(obs, player, consts, opp_private=None):
    """kagsim/Kaggle observation dict → flat array('d') for kg_set_state (own private exact; opponent private optional)."""
    SL, FLEN, FBASE, MAXU, NT, INVP, NI, NC = consts['STATE_LEN'], consts['FLEN'], consts['FBASE'], consts['MAXU'], consts['NT'], consts['INVP'], consts['N_ITEMS'], consts['N_CROPS']
    S = array.array('d', bytes(8 * SL))
    S[0] = obs.get('step', 0); S[1] = obs.get('day', S[0] // 24); S[2] = obs.get('hour', S[0] % 24)
    shops = list(((obs.get('town') or {}).get('unlocked_shops')) or [])[:8]; S[3] = len(shops)
    for i in range(8): S[4 + i] = SHOPS.index(shops[i]) if i < len(shops) and shops[i] in SHOPS else -1
    mk = obs.get('market') or {}
    for i, nm in enumerate(ITEM_NAMES[:9]):
        S[12 + i] = (mk.get('inventory') or {}).get(nm, 10000); S[21 + i] = (mk.get('prices') or {}).get(nm, 0)
    farms = obs.get('farms') or [{}, {}]
    for p in range(2):
        f = farms[p]; d = FBASE + p * FLEN
        S[d] = f.get('money', 0); S[d + 1] = f.get('hires_today', 0); S[d + 2] = len(f.get('unlocked_quadrants') or ['NW'])
        hands = f.get('hands') or []; nu = 1 + min(len(hands), MAXU - 1); S[d + 3] = nu
        fm = f.get('farmer') or [4, 4]; S[d + 4] = fm[0]; S[d + 4 + MAXU] = fm[1]
        for u in range(1, nu): S[d + 4 + u] = hands[u - 1][0]; S[d + 4 + MAXU + u] = hands[u - 1][1]
        tl = d + 4 + 2 * MAXU; tiles = f.get('tiles') or []
        for y in range(10):
            row = tiles[y] if y < len(tiles) else []
            for x in range(10):
                t = row[x] if x < len(row) else None; b = tl + (y * 10 + x) * NT
                for j in range(NT): S[b + j] = 0
                S[b + 6] = -1; S[b + 7] = -1
                if t is None: S[b] = KIND['EMPTY']
                elif isinstance(t, str): S[b] = KIND.get(t, 0)
                elif isinstance(t, dict):
                    k = t.get('kind', 'EMPTY'); S[b] = KIND.get(k, 0)
                    if k == 'PLANT':
                        S[b + 1] = ITI.get(t.get('crop'), 0); S[b + 2] = t.get('planted_day', 0); S[b + 3] = 1 if t.get('watered_today') else 0; S[b + 4] = t.get('consecutive_unwatered', 0)
                        S[b + 5] = t.get('yield_units', 0); S[b + 6] = t.get('max_lifespan_step', -1); S[b + 7] = t.get('fertilized_until_day', -1)
                    elif k in ('COOP', 'PASTURE') and t.get('animal'):
                        S[b + 1] = ITI.get(t.get('animal'), 0); S[b + 2] = t.get('placed_day', 0); S[b + 5] = t.get('yield_units', 0); S[b + 4] = t.get('consecutive_unfed', 0)
                        S[b + 8] = 1; S[b + 9] = 1 if t.get('fed_today') else 0; S[b + 10] = 1 if t.get('cared_today') else 0; S[b + 11] = 1 if t.get('fertilizer_available') else 0; S[b + 12] = t.get('pending_care_bonus', 0)
        pv = tl + 100 * NT
        priv = obs.get('private') if p == player else opp_private
        iv = pv + 1 + NI + NC
        for u in range(MAXU):
            for kk in range(INVP): S[iv + (u * INVP + kk) * 2] = -1; S[iv + (u * INVP + kk) * 2 + 1] = 0
        if priv:
            S[pv] = 1
            for i, nm in enumerate(ITEM_NAMES): S[pv + 1 + i] = (priv.get('shed') or {}).get(nm, 0) or 0
            for i, nm in enumerate(ITEM_NAMES[:NC]): S[pv + 1 + NI + i] = (priv.get('seeds') or {}).get(nm, 0) or 0
            for u, inv in enumerate((priv.get('inventories') or [])[:MAXU]):
                kk = 0
                for nm, q in (inv or {}).items():
                    if kk >= INVP: break
                    if nm in ITI and int(q or 0) > 0: S[iv + (u * INVP + kk) * 2] = ITI[nm]; S[iv + (u * INVP + kk) * 2 + 1] = int(q); kk += 1
        else: S[pv] = 0
    return S


class Lite:
    def __init__(self, seed=0, steps=720):
        self.lib, self.c = load()
        if self.lib is None: raise RuntimeError('kg_capi not available: %s' % _LOAD_LOG)
        self.g = self.lib.kg_new(ctypes.c_uint64(int(seed) & (2 ** 64 - 1)), steps)
    def __del__(self):
        try:
            if getattr(self, 'g', None): self.lib.kg_free(self.g)
        except Exception: pass
    def set_state(self, obs, player, seed_hint=0, opp_private=None):
        S = encode_state(obs, player, self.c, opp_private); self.set_flat(S, seed_hint)
    def set_flat(self, S, seed_hint=0): self.lib.kg_set_state(self.g, _ptr(S), ctypes.c_uint64(int(seed_hint) & (2 ** 64 - 1)))
    def observe_flat(self):
        S = array.array('d', bytes(8 * self.c['STATE_LEN'])); self.lib.kg_observe(self.g, _ptr(S)); return S
    def rollout(self, tapeA, tapeB, n_steps):
        out = array.array('d', [0.0, 0.0]); n = self.lib.kg_rollout(self.g, _ptr(tapeA), _ptr(tapeB), n_steps, _ptr(out)); return out[0], out[1], n
    def step_rec(self, recA, recB): self.lib.kg_step(self.g, _ptr(recA), _ptr(recB))
    def money(self, p): return self.lib.kg_money(self.g, p)
    def step_count(self): return self.lib.kg_step_count(self.g)
    def done(self): return self.lib.kg_done(self.g) == 1
    def set_exo(self, deltas, from_step, n_steps):
        """deltas: array('i') 长 n_steps*9(每步各品 +卖/−买), 从 from_step 起逐步注入市场;返回 None"""
        self.lib.kg_set_exo(self.g, _ptr(deltas), from_step, n_steps)
    def clear_exo(self): self.lib.kg_clear_exo(self.g)
    def exo_stats(self):
        out = array.array('d', [0.0, 0.0]); self.lib.kg_exo_stats(self.g, _ptr(out)); return out[0], out[1]
    def telemetry(self, p):
        out = array.array('d', bytes(8 * 40)); self.lib.kg_telemetry(self.g, p, _ptr(out))
        return {'produced': dict(zip(ITEM_NAMES[:9], out[0:9])), 'sold': dict(zip(ITEM_NAMES[:9], out[9:18])), 'discarded': dict(zip(ITEM_NAMES[:9], out[18:27])), 'refused_product': out[27], 'refused_seed': out[28], 'refused_animal': out[29], 'refused_hire': out[30], 'refused_land': out[31], 'hire_paid': out[32], 'sell_revenue': out[33], 'total_spend': out[34], 'sell_dead': out[35]}


def set_shop_schedule(names):
    lib, c = load()
    ids = array.array('i', [SHOPS.index(n) for n in names]); lib.kg_set_shop_schedule(_ptr(ids) if ids else None, len(ids))


def set_fixed_shops(on):
    lib, c = load(); lib.kg_set_fixed_shops(1 if on else 0)
