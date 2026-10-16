# 同局逐日状态对照: python state_trace.py A.py B.py seed [days]  (h12 快照: 钱/雇工/牛羊鹅/莓麦瓜格/已解锁地块/棚内成品)
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA, kagsim
A, B, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
DAYS = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else [0,2,4,6,8,10,11,12,14,16,18,20,22,24,26,28]
a = GA.load_agent(os.path.join(GA.DEV, A), 'a'); b = GA.load_agent(os.path.join(GA.DEV, B), 'b')
g = kagsim.Game(seed)
def snap(o, seat):
    f = o['farms'][seat]; crops = collections.Counter(); an = collections.Counter(); land = 0
    for row in f['tiles']:
        for t in row:
            if t == 'LOCKED': continue
            land += 1
            if isinstance(t, dict):
                if t['kind'] == 'PLANT': crops[t['crop']] += 1
                elif t['kind'] in ('PASTURE', 'COOP') and t.get('animal'): an[t['animal']] += 1
    shed = o['private']['shed'] if o['player'] == seat else {}
    inv = ' '.join('%s%d' % (k[:2], v) for k, v in shed.items() if v and k not in ('GOOSE','COW','SHEEP'))
    return '$%6d h%2d c%2d s%d g%d | 莓%2d 麦%2d 瓜%2d 地%3d | %s' % (f['money'], len(f['hands']), an['COW'], an['SHEEP'], an['GOOSE'], crops['STRAWBERRY'], crops['WHEAT'], crops['MELON'], land, inv[:34])
print('day | %-70s || %s' % (A, B))
for si in range(720):
    o0, o1 = g.observe(0), g.observe(1)
    if si % 24 == 12 and (si // 24) in DAYS:
        print('%3d | %-70s || %s' % (si // 24, snap(o0, 0), snap(o1, 1)))
    g.step(a.agent(o0), b.agent(o1))
o0, o1 = g.observe(0), g.observe(1)
print('final %d vs %d' % (o0['farms'][0]['money'], o1['farms'][1]['money']))
