# -*- coding: utf-8 -*-
# 0926 自镜像 book 补丁: 在已打包文件(h26: 镜像锁 + 按步预算)上嵌入 book 表、打开 J1C_BOOK, 并只在「同底盘镜像局」查表
#   (144 步双方农场逐格相同且钱差 0 = tetsutani/guru 克隆;其余局照旧 rollout 再选 / 镜像锁)。
#   证据: 0926 h26 在 2200-2400 段 15 负局里 9 局是同底盘镜像(钱差恰 0);book = 对裸 tetsutani 离线实打的最优反应(intent/book_build.py STEP=144)。
#   用法: python tools/patch_book.py <in.py> <out.py> <book.json> [BOOK_MIN=0]
import sys, io, json, zlib, base64
src, dst, bookf = sys.argv[1], sys.argv[2], sys.argv[3]; bmin = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
s = io.open(src, encoding='utf-8').read()


def rep(a, b, count=1):
    global s
    n = s.count(a)
    assert n == count, ('匹配数', n, a[:80])
    s = s.replace(a, b)


book = json.load(open(bookf))
blob = base64.b64encode(zlib.compress(json.dumps(book, separators=(',', ':')).encode('utf-8'), 9)).decode('ascii')
rep("_BOOK_B64 = ''\n", "_BOOK_B64 = '%s'   # 0926 自镜像 book: step %s, %d 条目, 对手 %s, F=%s\n" % (blob, book.get('step'), len(book.get('entries') or {}), book.get('opp'), book.get('F')))
rep("J1C_BOOK = False\n", "J1C_BOOK = True; BOOK_SELF_ONLY = True   # 0926: 只在同底盘镜像局(144 步逐格相同且钱差 0)查表\n")
rep("J1C_BOOK_MIN = 0.0\n", "J1C_BOOK_MIN = %.1f\n" % bmin)
rep("            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0\n",
    "            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0; _state['self_mirror'] = bool(nd == 0 and abs(lead) < 0.5)\n")
rep("    if J1C_BOOK:\n        try: bp = _book_pick(step, my, shops, mykey, cands)\n",
    "    if J1C_BOOK and (not BOOK_SELF_ONLY or _state.get('self_mirror')):\n        try: bp = _book_pick(step, my, shops, mykey, cands)\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, '| book 条目', len(book.get('entries') or {}), '| BOOK_MIN', bmin)
