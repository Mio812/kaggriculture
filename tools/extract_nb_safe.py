# -*- coding: utf-8 -*-
# 0928 通用安全提取(不执行笔记本代码):依次尝试 FILES['main.py'](b85+zlib)/ SOURCE_PARTS(b85+lzma)/ SOURCE_B85(b85+zlib)/ 末尾 %%writefile main.py;
#   有 EXPECTED sha 就校验;末尾补「最后 callable」入口绑定(Kaggle 语义)。用法: python tools/extract_nb_safe.py <笔记本目录名> <输出名>
import sys, os, json, ast, base64, zlib, lzma, hashlib, glob
KD = '/mnt/d/kaggle/data/kernels'; DEV = '/home/mio/kaggriculture/dev'
d, outname = sys.argv[1], sys.argv[2]
nb = json.load(open(glob.glob(os.path.join(KD, d, '*.ipynb'))[0], encoding='utf-8'))
cells = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
def lit(src, name):
    try: tree = ast.parse(src)
    except SyntaxError: return None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            try: return ast.literal_eval(node.value)
            except Exception: return None
src = None; how = None; exp = None
for c in cells:
    F = lit(c, 'FILES')
    if isinstance(F, dict) and 'main.py' in F:
        src = zlib.decompress(base64.b85decode(F['main.py'])); how = 'FILES'; E = lit(c, 'EXPECTED'); exp = (E or {}).get('main.py') if isinstance(E, dict) else None; break
if src is None:
    parts = []
    for c in cells:
        try: tree = ast.parse(c)
        except SyntaxError: continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'append' and getattr(node.func.value, 'id', '') == 'SOURCE_PARTS': parts.append(ast.literal_eval(node.args[0]))
    if parts:
        src = lzma.decompress(base64.b85decode(''.join(parts))); how = 'SOURCE_PARTS'
        for c in cells:
            e = lit(c, 'EXPECTED_MAIN_SHA256')
            if e: exp = e
if src is None:
    for c in cells:
        b = lit(c, 'SOURCE_B85')
        if b: src = zlib.decompress(base64.b85decode(b)); how = 'SOURCE_B85'; exp = lit(c, 'EXPECTED_MAIN_SHA256'); break
if src is None:
    for c in reversed(cells):
        if c.lstrip().startswith('%%writefile') and 'main.py' in c.split('\n', 1)[0]: src = c.split('\n', 1)[1].encode('utf-8'); how = 'writefile'; break
if src is None:                                                          # 0928 通用兜底:任意长字符串字面量 × 白名单解码链(b85/b64 × lzma/zlib/gzip), 解出能编译的 Python 源码才收
    import gzip as _gz
    DEC = (('b85+lzma', base64.b85decode, lzma.decompress), ('b85+zlib', base64.b85decode, zlib.decompress), ('b85+gzip', base64.b85decode, _gz.decompress),
           ('b64+gzip', base64.b64decode, _gz.decompress), ('b64+zlib', base64.b64decode, zlib.decompress), ('b64+lzma', base64.b64decode, lzma.decompress))
    for c in cells:
        try: tree = ast.parse(c)
        except SyntaxError: continue
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)): continue
            try: v = ast.literal_eval(node.value)
            except Exception: continue
            if isinstance(v, (tuple, list)) and all(isinstance(x, str) for x in v): v = ''.join(v)
            if not (isinstance(v, str) and len(v) > 20000): continue
            for nm, d1, d2 in DEC:
                try:
                    b = d2(d1(v)); compile(b.decode('utf-8'), 'main.py', 'exec')
                    if b'def ' in b: src = b; how = '%s:%s' % (node.targets[0].id, nm); break
                except Exception: continue
            if src is not None: break
        if src is not None:
            exp = lit(c, 'EXPECTED_MAIN_SHA256') or lit(c, 'EXPECTED_SHA256')
            if not isinstance(exp, str): exp = None
            break
assert src is not None, '未识别格式'
ok = (hashlib.sha256(src).hexdigest() == exp) if exp else None
s = src.decode('utf-8').replace('\r\n', '\n'); compile(s, outname, 'exec')
s += ('\n\n# 0928 本地绑定: Kaggle 取最后一个 callable 当入口(0928 修:最后 callable 若内部调用全局 agent, 如 flex C95 的 c94_submission_agent, 则不重绑, 否则自调用无限递归)\n'
      '_kg_last = [_v for _v in list(globals().values()) if callable(_v)][-1]\n'
      'if "agent" not in getattr(getattr(_kg_last, "__code__", None), "co_names", ()): agent = _kg_last\n')
open(os.path.join(DEV, outname), 'w', encoding='utf-8', newline='\n').write(s)
print('%-60s %s sha %s → %s (%d B)' % (d[:60], how, {True: 'ok', False: 'MISMATCH', None: '无校验'}[ok], outname, len(s)))
