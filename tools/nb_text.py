# -*- coding: utf-8 -*-
# 0926: 笔记本 → 可读文本(markdown 全文 + 代码单元的文本输出, 截断);用法: python tools/nb_text.py <nb.ipynb> [max_out_chars]
import sys, json
nb = json.load(open(sys.argv[1], encoding='utf-8')); MX = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
for i, c in enumerate(nb.get('cells', [])):
    src = ''.join(c.get('source', []))
    if c.get('cell_type') == 'markdown':
        print(src.strip()); print()
    else:
        outs = []
        for o in c.get('outputs', []):
            if o.get('output_type') == 'stream': outs.append(''.join(o.get('text', [])))
            elif 'data' in o and 'text/plain' in o['data']: outs.append(''.join(o['data']['text/plain']))
        t = '\n'.join(outs).strip()
        if t: print('[输出 %d] ' % i + (t[:MX] + (' …(截断)' if len(t) > MX else ''))); print()
