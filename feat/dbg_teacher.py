# 老师标签为什么一行都没写出来: 逐层剥。
import os, sys, json
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import teacher_run as TR
import grand_arena as GA

eid, seat = 105502929, 1
jl = '/tmp/dbg_t.jsonl'
for p in (jl, jl + '.err'):
    if os.path.exists(p):
        os.remove(p)
os.environ['BC_DUMP'] = jl
os.environ['BC_RATE'] = '1.0'
os.environ['BC_ERR'] = jl + '.err'
mod = GA.load_agent('/home/mio/kaggriculture/dev/vNE3_bc.py', 'dbg')
print('模块有 _TEACHER:', hasattr(mod, '_TEACHER'), mod._TEACHER)

d = json.load(open(TR.GOLD + '/%d.json' % eid))
steps = d['steps']
print('steps', len(steps), 'seat cells', len(steps[5]))
c = steps[5][seat]
print('seat%d step5 keys' % seat, list(c.keys()), 'obs is None:', c.get('observation') is None)
o5 = c.get('observation')
print('obs keys', list(o5.keys()) if o5 else None)
print('action', json.dumps(c.get('action'))[:200])

nz = 0
for t in range(len(steps)):
    cc = steps[t][seat]
    if (cc.get('observation') or {}).get('farms'):
        nz += 1
print('该席位带完整 obs 的步数 %d / %d' % (nz, len(steps)))

hits = [0, 0, 0]
for t in range(120):
    cc = steps[t][seat]
    o = cc.get('observation')
    a = cc.get('action')
    if not o or 'farms' not in o or not a:
        continue
    o['player'] = seat
    u = TR.units_of(o)
    ops = [a.get('farmer')] + list(a.get('hands') or [])
    ops = ops[:len(u)] + [None] * max(0, len(u) - len(ops))
    tgt = [u[j] if ops[j] else None for j in range(len(u))]
    mod._TEACHER['ops'] = ops
    mod._TEACHER['tgt'] = tgt
    hits[0] += 1
    try:
        mod.agent(o)
        hits[1] += 1
    except Exception as e:
        if hits[2] == 0:
            import traceback
            traceback.print_exc()
        hits[2] += 1
print('喂了 %d 步, agent 正常返回 %d, 抛异常 %d' % tuple(hits))
print('jsonl 存在:', os.path.exists(jl), os.path.getsize(jl) if os.path.exists(jl) else 0)
if os.path.exists(jl + '.err'):
    print('--- BC_ERR 前 1500 字 ---')
    print(open(jl + '.err').read()[:1500])
