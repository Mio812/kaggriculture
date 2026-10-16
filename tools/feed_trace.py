# 饲料链逐小时追踪: 钱 / 仓麦 / 未喂数 / 场上动物 / 单位动作 / 市场单 (定位饿逃机制)
# 用法: python feed_trace.py vN9a.py 300001 d_from d_to
import sys
from collections import Counter
from kaggle_environments import make

path = sys.argv[1]; seed = int(sys.argv[2])
d0 = int(sys.argv[3]) if len(sys.argv) > 3 else 3
d1 = int(sys.argv[4]) if len(sys.argv) > 4 else 5
env = make('kaggriculture', configuration={'seed': seed})
env.run([path, 'pass'])
print('== %s seed%d final %.0f ==' % (path, seed, env.state[0]['reward'] or 0))
for si in range(d0 * 24, min(len(env.steps), (d1 + 1) * 24)):
    st = env.steps[si][0]
    ob = st['observation']; me = ob['farms'][0]; priv = ob['private']
    a = st.get('action') or {}
    unfed = placed = 0
    for row in me['tiles']:
        for t in row:
            if isinstance(t, dict) and t.get('animal'):
                placed += 1
                if not t.get('fed_today'): unfed += 1
    ops = [a.get('farmer')] + list(a.get('hands') or [])
    oc = Counter((o[0] if o else 'NONE') for o in ops)
    inv_w = sum(iv.get('WHEAT', 0) for iv in priv.get('inventories') or [])
    mk = ' '.join('%s%s%s' % (o[0][:4], (':' + str(o[1])[:4]) if len(o) > 1 else '', (':' + str(o[2])) if len(o) > 2 else '') for o in (a.get('market') or []))
    print('d%d h%02d $%5.0f shedW=%2d invW=%2d placed=%d unfed=%d shedAnim=%d | %s | %s' % (
        ob['day'], ob['hour'], me['money'], (priv.get('shed') or {}).get('WHEAT', 0), inv_w, placed, unfed,
        sum((priv.get('shed') or {}).get(s, 0) for s in ('COW', 'SHEEP', 'GOOSE')),
        ' '.join('%s:%d' % kv for kv in sorted(oc.items())), mk))
