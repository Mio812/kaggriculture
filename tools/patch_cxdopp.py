# -*- coding: utf-8 -*-
# 0926 对手影子 · 廉价版: 同底盘镜像局(144 步逐格相同且钱差 0)里, 每步把「对手原生路线本步的市场单」(front_run 钩子已算好的 ch.opponent_plan[step])
#   交给底盘 CXD 层作对手模型(ns['_CXD_MODELS']), 其余局保持空(= 底盘原假设: 对手下与我方相同的单)。
#   上限实验(oracle_cxd.py, 对手真实当步卖单): 对裸 tetsutani 两网格 150 → 165 / 256(z ≈ +3.0)。
#   用法: python tools/patch_cxdopp.py <in.py(h28 起, 含新版镜像锁与 front_run 修复)> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
def rep(a, b, count=1):
    global s
    n = s.count(a); assert n == count, ('匹配数', n, a[:80]); s = s.replace(a, b)
rep("            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0\n",
    "            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0; _state['self_mirror'] = bool(nd == 0 and abs(lead) < 0.5)\n")
rep("                    _hy_opp_plan(obs, step)\n",
    "                    _hy_opp_plan(obs, step)\n"
    "                    if _state.get('self_mirror'):                                  # 0926: CXD 对手模型 = 对手原生路线本步市场单(同底盘镜像局)\n"
    "                        try:\n"
    "                            _pl = _HY['impl'].chassis.opponent_plan; _ns = _HY['ns']\n"
    "                            if _pl and step < len(_pl) and '_CXD_MODELS' in _ns:\n"
    "                                _mk = [list(o) for o in ((_pl[step] or {}).get('market') or []) if o]\n"
    "                                _ns['_CXD_MODELS'][:] = [_mk] if _mk else []\n"
    "                        except Exception: pass\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
