# -*- coding: utf-8 -*-
# 把 dev_vT4.py + 路由表 JSON 打成单文件提交版(路由表内嵌;只保留成员的 tape/shops/score/prefix)。
# 用法: python tools/pack_router.py <router.json> <out.py> [tag]
import sys, json, ast, os
router_path, out_path = sys.argv[1], sys.argv[2]
tag = sys.argv[3] if len(sys.argv) > 3 else 'vT4'
src = open(os.path.join(os.environ.get('KAG_ROOT', 'D:/kaggle/kaggriculture'), os.environ.get('SRC', 'dev_vT4.py')), encoding='utf-8').read()
R = json.load(open(router_path))
slim = {'family': R.get('family'), 'base': R.get('base'), 'playbook': R.get('playbook'),
        'members': [{'name': m.get('name'), 'seat': m.get('seat'), 'day': m.get('day'), 'shops': m.get('shops'), 'score': m.get('score'),
                     'prefix': m.get('prefix'), 'state': m.get('state'), 'tape': m['tape']} for m in R['members']]}
import zlib, base64
blob = base64.b64encode(zlib.compress(json.dumps(slim, separators=(',', ':'), ensure_ascii=False).encode('utf-8'), 9)).decode('ascii')
out = []
for ln in src.split('\n'):
    if ln.startswith("_R = json.load(open(os.environ['ROUTER_FILE']))"):
        out.append("import zlib, base64")
        out.append("_R = json.loads(zlib.decompress(base64.b64decode(%r)).decode('utf-8'))   # 内嵌路由表(zlib+base64):族 %s, %d 名成员(Kaggle 公开回放数据)" % (blob, slim['family'], len(slim['members'])))
    elif ln.startswith("BOUNDARIES = tuple(int(x) for x in os.environ.get('VT4_BOUNDS', '144,216,288,360').split(','))") or ln.startswith("BOUNDARIES = tuple(int(x) for x in os.environ.get('VT6_BOUNDS', '144,216,288,360').split(','))"):
        out.append("BOUNDARIES = (144, 216, 288, 360)")
    elif ln.startswith("_LOG = os.environ.get('VT6_LOG')"):
        out.append("_LOG = None")
    elif ln.startswith("MKT_MODE = os.environ.get('VT4_MKT', 'tape')"):
        out.append("MKT_MODE = 'tape'")
    elif ln.startswith("MARGIN = float(os.environ.get('VT4_MARGIN', '1e9'))"):
        out.append("MARGIN = 1e9")
    elif ln.startswith("FLOOR = float(os.environ.get('VT4_FLOOR', '0'))"):
        out.append("FLOOR = 0.0")
    else:
        out.append(ln)
pkg = '# -*- coding: utf-8 -*-\n# %s 打包提交版:族内按开店序列切带的录带路由器;纯标准库, 无外部路径。\n' % tag + '\n'.join(out)
ast.parse(pkg)
bad = [l for l in pkg.split('\n') if 'os.environ' in l and not l.strip().startswith('#')]
assert not bad, bad[:2]
open(out_path, 'w', encoding='utf-8').write(pkg)
print('packed %s: %.1f MB, %d members' % (out_path, len(pkg.encode('utf-8')) / 1e6, len(slim['members'])))
