# -*- coding: utf-8 -*-
# 从 ahmedberatozer 笔记本(cell 4 以 SOURCE_BYTES = b''.join((...)) 内嵌 main.py, 带 SHA256)提取 main.py 原文 → dev/ext_ahmedNN.py(保留原文含许可证/NOTICE, 校验哈希)
#   用法: python tools/extract_ahmed_nb.py <notebook.ipynb> <out.py>
import json, sys, ast, hashlib
nb = json.load(open(sys.argv[1], encoding='utf-8')); out = sys.argv[2]
cell = next(c for c in nb['cells'] if c['cell_type'] == 'code' and 'SOURCE_BYTES' in ''.join(c['source']))
src = ''.join(cell['source'])
tree = ast.parse(src); expected = None; blob = None
for node in ast.walk(tree):
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        if node.targets[0].id == 'EXPECTED_MAIN_SHA256': expected = ast.literal_eval(node.value)
        if node.targets[0].id == 'SOURCE_BYTES':
            call = node.value; assert isinstance(call, ast.Call) and call.func.attr == 'join'
            parts = [ast.literal_eval(e) for e in call.args[0].elts]; blob = b''.join(parts)
assert blob is not None and expected is not None
h = hashlib.sha256(blob).hexdigest(); assert h == expected, ('sha mismatch', h, expected)
text = blob.decode('utf-8').replace('\r\n', '\n')
open(out, 'w', encoding='utf-8', newline='\n').write(text)
print('wrote %s: %d bytes, %d lines, sha256 %s (verified)' % (out, len(blob), text.count('\n'), h[:12]))
