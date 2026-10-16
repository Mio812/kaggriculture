# -*- coding: utf-8 -*-
"""probe_replay.py — 探一局已缓存回放的结构, 并验证「从回放重建的带」== 已有的 12 条带之一。
用法: python probe_replay.py <replay.json> <tape.json>
"""
import json
import sys
import hashlib

rep_path = sys.argv[1]
tape_path = sys.argv[2] if len(sys.argv) > 2 else None

rep = json.load(open(rep_path))
print('top keys:', sorted(rep.keys()))
print('n steps:', len(rep['steps']))
print('rewards:', rep.get('rewards'))
print('info keys:', sorted((rep.get('info') or {}).keys()))
print('info:', json.dumps(rep.get('info'), ensure_ascii=False)[:600])
cfg = rep.get('configuration') or {}
print('configuration:', json.dumps({k: v for k, v in cfg.items() if k != 'agentTimeout'}, ensure_ascii=False)[:800])

s0 = rep['steps'][0]
print('step0 seat keys:', [sorted(x.keys()) for x in s0])
ob0 = s0[0]['observation']
print('ob0 keys:', sorted(ob0.keys()))
for k in ('step', 'seed', 'remainingOverageTime'):
    if k in ob0:
        print('  ob0[%s] = %r' % (k, ob0[k]))
print('ob0 town keys:', sorted((ob0.get('town') or {}).keys()) if isinstance(ob0.get('town'), dict) else type(ob0.get('town')))
print('step0 actions:', [json.dumps(x.get('action'), ensure_ascii=False)[:120] for x in s0])
print('step1 actions:', [json.dumps(x.get('action'), ensure_ascii=False)[:120] for x in rep['steps'][1]])
print('last step actions:', [json.dumps(x.get('action'), ensure_ascii=False)[:120] for x in rep['steps'][-1]])
last = rep['steps'][-1]
for p in (0, 1):
    try:
        print('final money seat %d:' % p, last[p]['observation']['farms'][p]['money'])
    except Exception as e:
        try:
            print('final money seat %d (from seat0 obs):' % p, last[0]['observation']['farms'][p]['money'])
        except Exception as e2:
            print('final money seat %d: ERR %s / %s' % (p, e, e2))

if tape_path:
    tp = json.load(open(tape_path))
    tape = tp['tape']
    print('--- stored tape:', tape_path, 'seed', tp['seed'], 'name', tp['name'], 'len', len(tape))
    for off in (0, 1):
        for seat in (0, 1):
            acts = [rep['steps'][t][seat].get('action') for t in range(off, off + len(tape))]
            same = sum(1 for a, b in zip(acts, tape) if a == b)
            if same > len(tape) * 0.5:
                print('  MATCH off=%d seat=%d same=%d/%d exact=%s' % (off, seat, same, len(tape), acts == tape))
    # 找 seed
    for cand_name, cand in (('cfg.seed', cfg.get('seed')), ('ob0.seed', ob0.get('seed'))):
        print('  seed candidate %s = %r (tape seed %r)' % (cand_name, cand, tp['seed']))
    # h100 口径
    for off in (0, 1):
        for seat in (0, 1):
            acts = [rep['steps'][t][seat].get('action') for t in range(off, off + 100)]
            h = hashlib.sha1(json.dumps(acts, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]
            if h == tp['h100']:
                print('  h100 MATCH off=%d seat=%d -> %s' % (off, seat, h))
