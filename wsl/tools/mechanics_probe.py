# 知识守门探针 v2: 承重机制逐条行为实测; 已纳入 0908 新发现(农夫每晚回出生点L879/背包夜清L882)
import hashlib, json, os
from kaggle_environments import make

ENG_DIR = os.path.dirname(__import__('kaggle_environments').__file__) + '/envs/kaggriculture/'
BASE = '/mnt/d/kaggle/data/mechanics_baseline.json'
results = []

def probe(name):
    def deco(fn):
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, 'EXC %s' % str(e)[:80]
        results.append((name, ok))
        print('%s %-24s %s' % ('PASS' if ok else '✗FAIL', name, detail), flush=True)
        return fn
    return deco

def fresh(seed=777):
    env = make('kaggriculture', configuration={'seed': seed})
    env.reset(2)
    return env

def act(farmer=None, market=None):
    return {'farmer': farmer or ['PASS'], 'hands': [], 'market': market or []}

def run_day(env, plan):
    """plan: {hour: farmer_action 或 (action, market)}; 跑满当日剩余小时."""
    while True:
        ob = env.state[0]['observation']
        h = ob['hour']
        p = plan.get(h, ['PASS'])
        fa, mk = (p if isinstance(p, tuple) else (p, []))
        env.step([act(fa, mk), act()])
        if env.state[0]['observation']['hour'] == 0:
            return

def tile(env, x, y):
    return env.state[0]['observation']['farms'][0]['tiles'][y][x]

@probe('P1_引擎指纹')
def p1():
    h = hashlib.md5(open(ENG_DIR + 'kaggriculture.py', 'rb').read()).hexdigest()[:12]
    ver = getattr(__import__('kaggle_environments'), '__version__', '?')
    cur = {'md5': h, 'ver': ver}
    old = json.load(open(BASE)) if os.path.exists(BASE) else None
    json.dump(cur, open(BASE, 'w'))
    if old and old != cur:
        return False, '引擎变更! %s->%s 全常数需重验' % (old, cur)
    return True, '%s ver=%s' % (h, ver)

@probe('P2_市场参数表')
def p2():
    import importlib.util
    spec = importlib.util.spec_from_file_location('kg', ENG_DIR + 'kaggriculture.py')
    kg = importlib.util.module_from_spec(spec); spec.loader.exec_module(kg)
    EXPECT = {'WHEAT': (25, 400), 'CARROT': (35, 450), 'TOMATO': (60, 200), 'STRAWBERRY': (120, 100),
              'MELON': (250, 300), 'EGG': (50, 332), 'MILK': (160, 122), 'WOOL': (200, 105), 'FERTILIZER': (100, 200)}
    for it, (b, T) in EXPECT.items():
        p = kg.MARKET_PARAMS[it]
        if (p['base'], p['T']) != (b, T):
            return False, '%s 漂移 %s' % (it, p)
    return True, '9品 base/T 全符'

@probe('P3_夜重置(农夫+背包)')
def p3():
    env = fresh()
    run_day(env, {0: (['PASS'], [['BUY_PRODUCT', 'WHEAT', 4]]), 1: ['PICKUP', 'WHEAT', 2], 2: ['WEST']})
    ob = env.state[0]['observation']
    f = ob['farms'][0]['farmer']
    inv = (ob.get('private') or {}).get('inventories', [{}])[0]
    shed_w = (ob.get('private') or {}).get('shed', {}).get('WHEAT', 0)
    ok = f == [4, 4] and inv.get('WHEAT') in (None, 0) and shed_w == 4
    return ok, 'd1晨 farmer%s 手麦%s 仓麦%d (期望[4,4]/0/4=夜传送+背包入仓)' % (f, inv.get('WHEAT', 0), shed_w)

@probe('P4_照料银行')
def p4():
    env = fresh()
    # d0: 买羊买麦, 西移建牧场于(3,4), 取羊放置, 喂+照料
    run_day(env, {0: (['WEST'], [['BUY_ANIMAL', 'SHEEP', 1], ['BUY_PRODUCT', 'WHEAT', 20]]),
                  1: ['BUILD_PASTURE'], 2: ['EAST'], 3: ['PICKUP', 'SHEEP', 1], 4: ['PICKUP', 'WHEAT', 2],
                  5: ['WEST'], 6: ['PLACE', 'SHEEP'], 7: ['FEED'], 8: ['CARE']})
    # d1-d5: 每晨取麦→西移→喂→照料
    for _ in range(5):
        run_day(env, {1: ['PICKUP', 'WHEAT', 2], 2: ['WEST'], 3: ['FEED'], 4: ['CARE']})
    t = tile(env, 3, 4)
    y = t.get('yield_units') if isinstance(t, dict) else None
    return y == 6, 'd6晨 首产=%s (期望6=基1+银行5,封顶6)' % y

@probe('P5_莓生命周期')
def p5():
    env = fresh()
    run_day(env, {0: (['WEST'], [['BUY_SEED', 'STRAWBERRY', 1]]), 2: ['PLANT', 'STRAWBERRY'], 3: ['WATER']})
    yields = {}
    for d in range(1, 18):
        run_day(env, {1: ['WEST'], 2: ['WATER']})
        t = tile(env, 3, 4)
        yields[d + 1] = t.get('yield_units') if isinstance(t, dict) and t.get('crop') == 'STRAWBERRY' else None
    seq = [yields.get(d) for d in (10, 12, 14, 16)]
    dead = yields.get(18) is None
    return seq == [1, 2, 3, 4] and dead, 'd10/12/14/16=%s d18死=%s (期望[1,2,3,4]/True)' % (seq, dead)

@probe('P6_瓜浇水累产')
def p6():
    env = fresh()
    run_day(env, {0: (['WEST'], [['BUY_SEED', 'MELON', 1]]), 2: ['PLANT', 'MELON'], 3: ['WATER']})
    snap = {}
    for d in range(1, 10):
        run_day(env, {1: ['WEST'], 2: ['WATER']})
        t = tile(env, 3, 4)
        snap[d + 1] = t.get('yield_units') if isinstance(t, dict) else None
    ok = snap.get(6) == 1 and snap.get(7) == 2 and snap.get(9) == 4
    return ok, 'yield路径 d6=%s d7=%s d9=%s (期望1/2/4: 初始1+窗口age6起每浇+1)' % (snap.get(6), snap.get(7), snap.get(9))

@probe('P7_夜入仓+晨可卖')
def p7():
    env = fresh()
    run_day(env, {0: (['WEST'], [['BUY_ANIMAL', 'COW', 1], ['BUY_PRODUCT', 'WHEAT', 20]]),
                  1: ['BUILD_PASTURE'], 2: ['EAST'], 3: ['PICKUP', 'COW', 1], 4: ['PICKUP', 'WHEAT', 2],
                  5: ['WEST'], 6: ['PLACE', 'COW'], 7: ['FEED']})
    run_day(env, {1: ['PICKUP', 'WHEAT', 2], 2: ['WEST'], 3: ['FEED'], 4: ['COLLECT_FERTILIZER']})
    ob = env.state[0]['observation']
    shed_f = (ob.get('private') or {}).get('shed', {}).get('FERTILIZER', 0)
    m0 = ob['farms'][0]['money']
    env.step([act(['PASS'], [['SELL', 'FERTILIZER', 1]]), act()])
    m1 = env.state[0]['observation']['farms'][0]['money']
    return shed_f >= 1 and m1 > m0, '夜后仓肥%d 晨卖钱差%+.0f (期望≥1/+90左右)' % (shed_f, m1 - m0)

print('---- %d/%d PASS ----' % (sum(1 for _, ok in results if ok), len(results)))
