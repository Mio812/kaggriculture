# 由 vNT1_bc.py 生成 vNE3_bc.py: 只换全局特征块。老师标签匹配逻辑一个字不动。
import io, hashlib

SRC = '/home/mio/kaggriculture/dev/vNT1_bc.py'
DST = '/home/mio/kaggriculture/dev/vNE3_bc.py'
s = io.open(SRC, encoding='utf-8').read()
assert s.count('import math\n') >= 1
s = s.replace('import math\n',
              "import math\nimport sys as _sys\n"
              "_sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')\n"
              "import engine_feat as _EF\n", 1)
i0 = s.index("                    _g = [day, hour, _round, len(units), money,")
i1 = s.index("                    _ch = -1")
s = s[:i0] + "                    _g = _EF.eng_global(obs, int(obs.get('player', 0)), _round)\n" + s[i1:]
io.open(DST, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
