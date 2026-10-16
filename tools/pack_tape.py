# -*- coding: utf-8 -*-
# 把 dev_vT1.py + 一条录带打成单文件提交版。用法: python tools/pack_tape.py <tape.json> <out.py>
import sys, json, ast
tape_path, out_path = sys.argv[1], sys.argv[2]
src = open('D:/kaggle/kaggriculture/dev_vT1.py', encoding='utf-8').read()
tape = json.load(open(tape_path))
out = []
for ln in src.split('\n'):
    if ln.startswith("_T = json.load(open(os.environ['TAPE_FILE']))"):
        out.append("_T = json.loads(%r)   # 内嵌录带:ep %s %s 席%s 原局 %s(Kaggle 公开回放数据)" % (
            json.dumps({'tape': tape['tape'], 'seat': tape.get('seat', 0)}, separators=(',', ':')), tape.get('ep'), tape.get('name'), tape.get('seat'), tape.get('day')))
    elif ln.startswith("GUARD = os.environ.get('VT_GUARD', '1') == '1'"):
        out.append("GUARD = False    # 0909 夜:所有「护栏 2」读数其实是无护栏(VT_GUARD=2 时 GUARD=False);带护栏的包对 vN22c 0/16 ⇒ 护栏一律关")
    elif "mode = os.environ.get('VT_GUARD', '1')" in ln:
        out.append(ln.replace("os.environ.get('VT_GUARD', '1')", "'2'"))
    elif ln.startswith("SEG = int(os.environ.get('VT_SEG', '72'))"):
        out.append("SEG = 72")
    else:
        out.append(ln)
pkg = '\n'.join(out)
ast.parse(pkg)
bad = [l for l in pkg.split('\n') if 'os.environ' in l and not l.strip().startswith('#')]
assert not bad, bad[:2]
open(out_path, 'w', encoding='utf-8').write(pkg)
print('packed %s %d KB' % (out_path, len(pkg) // 1024))
