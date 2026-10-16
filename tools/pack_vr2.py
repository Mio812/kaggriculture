# -*- coding: utf-8 -*-
# 把 dev_vR2.py + intent/planc.py + intent/market_model.py 打成单文件提交版, 烤入指定基因组 JSON。
# 用法: python tools/pack_vr2.py <genome.json> <out.py> [tag]
import sys, os, json, ast
src = 'D:/kaggle/kaggriculture'
genome_path, out_path = sys.argv[1], sys.argv[2]
tag = sys.argv[3] if len(sys.argv) > 3 else 'vR2'
mm = open(src + '/intent/market_model.py', encoding='utf-8').read().split("\nif __name__ == '__main__':")[0]
pc = open(src + '/intent/planc.py', encoding='utf-8').read().split("\nif __name__ == '__main__':")[0]
ex = open(src + '/dev_vR2.py', encoding='utf-8').read()
lines = ex.split('\n'); out = []; skip = False; drop_block = False
for ln in lines:
    if skip:
        if ')' in ln:
            skip = False
        continue
    if ln.startswith('from market_model import'):
        continue
    if ln.startswith('from planc import'):
        skip = ')' not in ln
        continue
    if ln.startswith('for _p in ('):
        drop_block = True
        continue
    if drop_block:
        if ln.startswith(' ') or ln == '':
            continue
        drop_block = False
    if 'sys.path.insert' in ln or ln.startswith('_HERE = '):
        continue                     # kaggle_environments 用 exec 载入, 没有 __file__(精检 0909:NameError ⇒ 整局 PASS $3000)
    out.append(ln)
ex2 = '\n'.join(out)
assert 'GENOME = Genome()' in ex2, 'GENOME anchor missing'
g = json.load(open(genome_path))
g = g.get('genome', g)
i = ex2.index('GENOME = Genome()')
j = ex2.find('\n\n', i)
if j == -1:
    j = len(ex2)                     # 基因组读取块在文件末尾
ex2 = ex2[:i] + 'GENOME = Genome(**%r)   # 烤入基因组 %s\n' % (g, os.path.basename(genome_path)) + ex2[j:]
head = '# -*- coding: utf-8 -*-\n# %s 打包提交版:market_model + planc + dev_vR2 内联;基因组烤入;纯标准库, 无外部路径。\n' % tag
alias = '\n# 导入别名(dev_vR2 用 from market_model import MARKET as MKT, price as mkt_price)\nMKT = MARKET\nmkt_price = price\n'
pkg = head + '\n# ==== market_model.py ====\n' + mm + alias + '\n\n# ==== planc.py ====\n' + pc + '\n\n# ==== dev_vR2.py ====\n' + ex2
ast.parse(pkg)
# 静态检查:dev_vR2 正文用到的、来自两个模块的名字必须在包里有定义(精检 0909:MKT 未定义 ⇒ 卖单 NameError ⇒ 整局 PASS)
import re as _re
_names = set(_re.findall(r'\b(MKT|mkt_price|sell_allow|drain_per_day|surplus_cap|Genome|RANK|RINGS|CORE|HALF|CROPS|CROP_NAMES|crop_schedule|available_tiles|quad_open_day|quadrant_of|cheb_ring)\b', ex2))
_defined = set(_re.findall(r'^(?:def |class )?([A-Za-z_][A-Za-z_0-9]*)\s*(?:=|\(|:)', mm + alias + pc, flags=_re.M))
_missing = sorted(n for n in _names if n not in _defined)
assert not _missing, ('未定义的名字', _missing)
bad = [l for l in pkg.split('\n') if ('/mnt/d' in l or '/home/mio' in l or 'sys.path' in l) and not l.strip().startswith('#')]
assert not bad, bad[:3]
open(out_path, 'w', encoding='utf-8').write(pkg)
print('packed %s: %d lines, genome keys %d' % (out_path, pkg.count('\n'), len(g)))
