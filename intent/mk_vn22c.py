# vN22c = vN22a + CEM 周转参数(烤进 _P, 不靠运行时注入)。
# 参数来源 /mnt/d/kaggle/data/intent/cand_turnover_0909.json(0909 CEM 因子②搜索的最优候选)
#   68 局尺子 +5,944 ± 2,368(2.51σ);干净留出集 +6,218 ± 3,335
#   ⚠️ 机制闸不过(件/次收获 2.34→2.22)=> 它不是因子②的结果, 是【周转】效应, 尚未独立预注册确认。
# 烤成文件的理由: 规划器用 load_policy(CFG['ME']) 现载基座, 运行时注入进不去。
import io, json, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vN22a.py'
DST = '/home/mio/kaggriculture/dev/vN22c.py'
P = json.load(open('/mnt/d/kaggle/data/intent/cand_turnover_0909.json'))['p']
s = io.open(SRC, encoding='utf-8').read()
n = 0
for k, v in P.items():
    for pat in ("'%s': " % k,):
        i = s.find(pat)
        assert i >= 0, ('缺键', k)
        j = i + len(pat)
        e = min([x for x in (s.find(',', j), s.find('}', j)) if x > 0])
        old = s[i:e]
        s = s[:i] + "'%s': %r" % (k, v) + s[e:]
        n += 1
ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
m = __import__('importlib.util', fromlist=['x'])
print('%s  md5=%s  烤入 %d 个参数' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12], n))
# 自检: 载入后 _P 必须与 json 逐键相同
import importlib.util as ilu
sp = ilu.spec_from_file_location('vn22c_chk', DST)
mm = ilu.module_from_spec(sp); sp.loader.exec_module(mm)
bad = [k for k, v in P.items() if abs(float(mm._P[k]) - float(v)) > 1e-9]
print('自检: %s' % ('全部 %d 键一致 OK' % len(P) if not bad else '⛔ 不一致 %s' % bad))
assert not bad
