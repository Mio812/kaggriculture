# 0928 诊断:番茄块后期雇不到人 —— 看底盘原生路线在第 18-29 天每天几点雇人、雇几人(我方包对旧 tet, 指定店序), 以及附属地块每天的任务与是否雇到
import sys, importlib.util, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
PK, OPP, seed, me, shops = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5].split(',')
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A = load(PK, 'a'); B = load(OPP, 'b'); op = 1 - me
kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); hires = collections.defaultdict(list)
for t in range(719):
    om = g.observe(me); om['step'] = t; oo = g.observe(op); oo['step'] = t
    a = A.agent(om, None); b = B.agent(oo, None)
    n = sum(1 for o in a.get('market') or [] if o and o[0] == 'HIRE')
    if n and t >= 18 * 24: hires[t // 24].append((t % 24, n))
    acts = {me: a, op: b}; g.step(acts[0], acts[1])
impl = A._HY['impl']; rid = (impl.chassis.players.get(me) or {}).get('route'); tape = impl.chassis.routes.get(rid)
print('原生路线', rid)
for d in range(18, 30):
    nat = [(h, sum(1 for o in (tape[d * 24 + h].get('market') or []) if o and o[0] == 'HIRE')) for h in range(24) if d * 24 + h < 719 and any(o and o[0] == 'HIRE' for o in (tape[d * 24 + h].get('market') or []))] if tape else []
    print('d%d 原生带雇工(时, 人)%s | 实际我方雇工 %s' % (d, nat, hires.get(d)))
print('番茄块日志', (A._SE.get(me) or {}).get('log'))
