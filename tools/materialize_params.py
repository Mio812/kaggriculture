# 把搜索得到的参数写成一个独立 agent 文件(便于 precheck / 竞技场 / 提交): 替换 vN10p.py 里的 _V 与 _P 两行
# 用法: python materialize_params.py best.json out_agent.py
import sys, json, re
best = json.load(open(sys.argv[1]))
src = open('/home/mio/kaggriculture/dev/vN10p.py', encoding='utf-8').read()
V, P = best['V'], best['P']
src, n1 = re.subn(r'^_V = \{.*\}$', '_V = ' + repr(V), src, count=1, flags=re.M)
src, n2 = re.subn(r'^_P = \{.*\}$', '_P = ' + repr(P), src, count=1, flags=re.M)
assert n1 == 1 and n2 == 1, (n1, n2)
hdr = '# 由 tools/param_search.py(CEM, 大竞技场同尺配对钱差)搜出的参数, 来源 %s; gen=%s train_delta=%s valid=%s\n' % (
    sys.argv[1], best.get('gen'), best.get('train_delta'), best.get('valid'))
open(sys.argv[2], 'w', encoding='utf-8').write(hdr + src)
print('wrote', sys.argv[2], 'V:', V, 'P:', P)
