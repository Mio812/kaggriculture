p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/hourly_audit.py'
s = open(p).read()
if 'def post_action_shed' not in s:
    fn = '''SHED_TILES = {(4, 4), (5, 4), (4, 5), (5, 5)}


def post_action_shed(obs, act, pid, cap=100):
    """Shed contents AFTER this step's unit actions but BEFORE the market phase.
    Unit actions run first inside a step (interpreter L916-939), so an agent can DROP or
    PLACE a backpack into the shed and SELL it in the same turn."""
    shed = dict(obs['private']['shed'])
    invs = [dict(x) for x in obs['private']['inventories']]
    farm = obs['farms'][pid]
    pos = [tuple(farm['farmer'])] + [tuple(q) for q in farm['hands']]
    ops = [act.get('farmer')] + list(act.get('hands') or [])
    for i in range(len(pos)):
        o = ops[i] if i < len(ops) and ops[i] else ['PASS']
        if not isinstance(o, list) or not o:
            continue
        op = o[0]
        if op not in ('DROP', 'PICKUP', 'PLACE') or pos[i] not in SHED_TILES:
            continue
        inv = invs[i] if i < len(invs) else {}
        if op == 'DROP':
            for it, n in list(inv.items()):
                if n <= 0:
                    continue
                room = max(0, cap - sum(shed.values()))
                take = min(n, room)
                if take:
                    shed[it] = shed.get(it, 0) + take
                inv[it] = 0
        elif op == 'PICKUP' and len(o) >= 2:
            it = o[1]
            n = int(o[2]) if len(o) >= 3 else 1
            n = min(n, shed.get(it, 0))
            if n > 0:
                shed[it] -= n
                inv[it] = inv.get(it, 0) + n
        elif op == 'PLACE' and len(o) >= 2:
            it = o[1]
            if it in ANIMAL_COST:
                continue
            n = int(o[2]) if len(o) >= 3 else 1
            n = min(n, inv.get(it, 0), max(0, cap - sum(shed.values())))
            if n > 0:
                inv[it] -= n
                shed[it] = shed.get(it, 0) + n
    return shed


'''
    s = s.replace('def run(me_path, tape, label):', fn + 'def run(me_path, tape, label):')
    s = s.replace("            shed = dict(obs['private']['shed'])",
                  "            shed = post_action_shed(obs, act, pid)")
    open(p, 'w').write(s)
    print('patched post-action shed')
else:
    print('already')
