# REPS44b: 队列必须以原任务为头(否则单位被邻居任务截走, 原任务回拍卖给别人 → 折返更多)
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read()
old = "                _q = []; _cur = tile"
new = "                _q = [(x['kind'], tile)] if m else []; _cur = tile"
ro, rn = repr(old)[1:-1], repr(new)[1:-1]
c = s.count(ro); assert c == 1, ('anchor44b2', c); s = s.replace(ro, rn)
open(p, 'w', encoding='utf-8').write(s); print('REPS44b applied')
