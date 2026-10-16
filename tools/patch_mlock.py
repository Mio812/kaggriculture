# -*- coding: utf-8 -*-
# 0925 镜像锁(MLOCK)补丁 —— 同一套编辑作用于 dev_vT7.py(env 旗标)或已打包的提交文件(字面旗标)。
#   机制(证据: RUNS 0925 晚 刀锋局解剖): d6(144 步)双方农场逐格相同 = 同血统镜像局;h20 与裸底盘在 144 前逐步相同, 镜像局里判断层换带使胜率
#   V57 92.1→70.9%、v13 97.6→78.0%(裸底盘 d6 钱恒领先 $77-90 = 开局竞速已赢)。规则:
#     144 步: 逐格相同 且 我方钱领先 ≥ MLOCK_LEAD ⇒ 暂锁(不再选, 路由交还底盘原生 _router, front_run 钩子关闭 ⇒ 行为 = 裸底盘)
#     MLOCK_CHECK(216)步: 不同格数 ≤ MLOCK_TOL ⇒ 锁到终局;否则(对手自己换了带, 例如带判断层的 h17)⇒ 解锁: 当前路线设为底盘在跑的原生路线, 本步照常再选
#   h23 = TOL 0(逐格相同);V57/v13 的 216 步解锁局只差 1-4 格而裸底盘(一直锁)13/14 胜 ⇒ h23b 用容差。
#   用法: python tools/patch_mlock.py <in.py> <out.py> [literal] [TOL]
import sys, io
src, dst = sys.argv[1], sys.argv[2]
literal = len(sys.argv) > 3 and sys.argv[3] == 'literal'
tol = int(sys.argv[4]) if len(sys.argv) > 4 else 0
checks = [int(x) for x in (sys.argv[5] if len(sys.argv) > 5 else '216').split(',') if x]   # 复核步: h23/h23b = [216](只复核一次), h23c = [216, 288, 360](锁定期间每个再选步都复核)
s = io.open(src, encoding='utf-8').read()


def rep(a, b, count=1):
    global s
    n = s.count(a)
    assert n == count, ('匹配数', n, a[:80])
    s = s.replace(a, b)


# (a) 旗标
if literal:
    rep("HY_FRONTRUN = True\n",
        "HY_FRONTRUN = True\nMLOCK = True; MLOCK_LEAD = 1.0; MLOCK_CHECK = 216; MLOCK_TOL = %d; MLOCK_CHECKS = %r   # 0925 镜像锁\n" % (tol, checks))
else:
    rep("HY_FRONTRUN = os.environ.get('VT7_HY_FRONTRUN', '0') == '1'\n",
        "HY_FRONTRUN = os.environ.get('VT7_HY_FRONTRUN', '0') == '1'\n"
        "MLOCK = os.environ.get('VT7_MLOCK', '0') == '1'; MLOCK_LEAD = float(os.environ.get('VT7_MLOCK_LEAD', '1')); "
        "MLOCK_CHECK = int(os.environ.get('VT7_MLOCK_CHECK', '216')); MLOCK_TOL = int(os.environ.get('VT7_MLOCK_TOL', '0')); "
        "MLOCK_CHECKS = [int(x) for x in os.environ.get('VT7_MLOCK_CHECKS', '216').split(',') if x]   # 0925 镜像锁(见 tools/patch_mlock.py)\n")
# (b) 保存底盘原生路由
rep("        _HY['impl'].chassis.router = _hybrid_router\n",
    "        _HY['orig_router'] = _HY['impl'].chassis.router; _HY['impl'].chassis.router = _hybrid_router\n")
# (c) 锁定时路由交还原生
rep("    try:\n        rid = int(_state.get('route', 0))\n        vid = _hy_map(rid)\n",
    "    try:\n        if _state.get('mlock') and _HY.get('orig_router') is not None: return _HY['orig_router'](observation, step, state)   # 0925 镜像锁: 原生路由(= 裸底盘)\n"
    "        rid = int(_state.get('route', 0))\n        vid = _hy_map(rid)\n")
# (d) 辅助函数
HELPERS = '''def _mlock_diff(obs):
    """0925: 双方农场不同的格数(_j1_cell 口径, 草视同空)与 我方钱 − 对手钱。"""
    try:
        me = int(obs.get('player', 0)); fs = obs['farms']
        a = [[_j1_cell(x) for x in row] for row in fs[me]['tiles']]; b = [[_j1_cell(x) for x in row] for row in fs[1 - me]['tiles']]
        nd = sum(1 for y in range(len(a)) for x in range(len(a[y])) if a[y][x] != b[y][x])
        return nd, float(fs[me].get('money', 0) or 0) - float(fs[1 - me].get('money', 0) or 0)
    except Exception:
        return 999, 0.0


def _mlock_native_route(obs):
    """0925: 底盘原生路由正在跑的路线 → 我方路线 id(0-12 同号;V43 100-128 经 v43_idmap);映射不到返回 None。"""
    try:
        me = int(obs.get('player', 0)); vid = int((_HY['impl'].chassis.players.get(me) or {}).get('route'))
        if vid < 13 and vid in ROUTES: return vid
        m = _R.get('v43_idmap') or {}
        if str(vid) in m and int(m[str(vid)]) in ROUTES: return int(m[str(vid)])
    except Exception:
        pass
    return None


def _mlock_gate(obs, step):
    """0925 镜像锁: 返回 True = 本步不再选。"""
    try:
        if step == J1C_STEPS[0] and not _state.get('mlock_decided'):
            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0
            _J1.setdefault('mlock', []).append({'step': step, 'mirror': mir, 'ndiff': nd, 'lead': lead, 'act': 'lock' if (mir and lead >= MLOCK_LEAD) else 'none'})
            if mir and lead >= MLOCK_LEAD: _state['mlock'] = True; _state['mlock_prov'] = True
            return bool(_state.get('mlock'))
        if _state.get('mlock') and step in MLOCK_CHECKS:
            nd, lead = _mlock_diff(obs); mir = nd <= MLOCK_TOL
            nr = None if mir else _mlock_native_route(obs)
            if not mir and nr is not None:
                _state['mlock'] = False; _state['route'] = nr
                _J1.setdefault('mlock', []).append({'step': step, 'mirror': mir, 'ndiff': nd, 'lead': lead, 'act': 'unlock', 'native': nr})
                return False
            _J1.setdefault('mlock', []).append({'step': step, 'mirror': mir, 'ndiff': nd, 'lead': lead, 'act': 'keep', 'native': nr})
        return bool(_state.get('mlock'))
    except Exception:
        return bool(_state.get('mlock'))


def agent(obs, config=None):
'''
rep("def agent(obs, config=None):\n", HELPERS)
# (e) 再选前过镜像锁
rep("    if J1C and step in J1C_STEPS and _state.get('day6') and not _state.get('tom') and not _state.get('day27'):\n        try:\n            r2, info = _j1c_repick(obs, step)\n",
    "    if J1C and step in J1C_STEPS and _state.get('day6') and not _state.get('tom') and not _state.get('day27') and not (MLOCK and HYBRID and _mlock_gate(obs, step)):\n        try:\n            r2, info = _j1c_repick(obs, step)\n")
# (f) 锁定时不给底盘 front_run 对手计划
rep("                if HY_FRONTRUN and step >= 144:\n", "                if HY_FRONTRUN and step >= 144 and not _state.get('mlock'):\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, ('literal TOL=%d' % tol) if literal else '(env)')
