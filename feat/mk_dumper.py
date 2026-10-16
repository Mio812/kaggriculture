# 由 vNB5_bc.py 生成 vNE2_bc.py: 只换全局特征块(49 维 vN22a 派生 -> 283 维引擎派生)。
# 候选侧 _cf 一个字不动 —— 它本来就是引擎派生的。
import io, hashlib, sys

SRC = '/home/mio/kaggriculture/dev/vNB5_bc.py'
DST = '/home/mio/kaggriculture/dev/vNE2_bc.py'
s = io.open(SRC, encoding='utf-8').read()

# 1) 顶部挂 engine_feat
old = 'import math\n'
assert s.count(old) >= 1, 'anchor:import'
s = s.replace(old, 'import math\nimport sys as _sys\n'
                   "_sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')\n"
                   'import engine_feat as _EF\n', 1)

# 2) 全局特征块整段替换
i0 = s.index("                    _g = [day, hour, _round, len(units), money,")
i1 = s.index("                    _ch = next((_i for _i,(_a,_b,_c) in enumerate(_bc_rows)")
new = ("                    _g = _EF.eng_global(obs, int(obs.get('player', 0)), _round)\n")
s = s[:i0] + new + s[i1:]

io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  %d bytes' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12], len(s)))
print('NG =', __import__('importlib').import_module('engine_feat').ENG_NG if False else 'see engine_feat.ENG_NG')
