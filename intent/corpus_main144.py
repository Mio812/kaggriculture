# -*- coding: utf-8 -*-
# 0924:把 d6b 产出的 d6 库收成「m」版 = 144 层只保留人群主键(席位最多的那个键), 丢掉只被其它 144 键引用的 d6 带。
#   复刻 corpus_lib_0920_d6m 的形状(1 个 144 键)。用法: IN=index/corpus_lib_X_d6.json OUT=index/corpus_lib_X_d6m.json python intent/corpus_main144.py
import os, json
L = json.load(open(os.environ['IN'])); bk = L['by_key']
main = max(bk['144'], key=lambda k: len(bk['144'][k])) if bk.get('144') else None
bk['144'] = {main: bk['144'][main]} if main else {}
used = {k for b, d in bk.items() for ids in d.values() for k in ids}
drop = [k for k in L['tapes'] if k not in used]
for k in drop: del L['tapes'][k]
L['source'] = (L.get('source') or '') + ' | m: 144 layer main key only (%s)' % (main or '')[:12]
json.dump(L, open(os.environ['OUT'], 'w'))
print('m 版: 144 主键 %s(%d 带);丢 %d 条只被其它 144 键引用的带;保留 %d 条 → %s' % ((main or '')[:12], len(bk['144'].get(main, [])) if main else 0, len(drop), len(L['tapes']), os.environ['OUT']))
