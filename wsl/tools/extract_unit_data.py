# 单位级模仿数据抽取(BC 第 1 步, 0903): python extract_unit_data.py [--list /mnt/d/kaggle/data/bc/train_list.csv] [--limit N] [--out /mnt/d/kaggle/data/bc/npz] [--procs 12]
# 每 (回放, 席位) → npz: X[n, F] float16 特征, y[n] int16 动作类, meta[n, 4] (step, unit_idx, is_farmer, n_units)
# 状态 = steps[t][seat].observation(含 private); 动作 = steps[t+1][seat].action(偏移 +1, 逐位重放已验证)
import sys, os, json, csv, time
import numpy as np
import multiprocessing as mp
KINDS = ['EMPTY', 'LOCKED', 'WEED', 'PLANT', 'PASTURE', 'COOP']
CROPS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON']
ANIMALS = ['COW', 'SHEEP', 'GOOSE']
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
BASE_PX = {'WHEAT': 25, 'CARROT': 35, 'TOMATO': 60, 'STRAWBERRY': 120, 'MELON': 250, 'EGG': 50, 'MILK': 160, 'WOOL': 200, 'FERTILIZER': 100}
# 动作类: 移动 4 + 基本 9 + 带参 (PLANT×5, PICKUP×4[WHEAT/FERT/animal/other], PLACE) + PASS
CLASSES = ['PASS', 'NORTH', 'SOUTH', 'EAST', 'WEST', 'WATER', 'HARVEST', 'FERTILIZE', 'DIG', 'BUILD_COOP', 'BUILD_PASTURE', 'FEED', 'COLLECT_FERTILIZER', 'CARE', 'DROP', 'PLACE',
           'PLANT_WHEAT', 'PLANT_CARROT', 'PLANT_TOMATO', 'PLANT_STRAWBERRY', 'PLANT_MELON', 'PICKUP_WHEAT', 'PICKUP_FERTILIZER', 'PICKUP_ANIMAL', 'PICKUP_OTHER']
CI = {c: i for i, c in enumerate(CLASSES)}
R = 2   # 局部窗 5×5
TILE_F = len(KINDS) + len(CROPS) + len(ANIMALS) + 8   # kind, crop, animal, [age/30, watered, fed, cared, fert_avail, fertilized, yield/6, dry/2]
def label(ac):
    if not ac: return CI['PASS']
    op = ac[0]
    if op == 'PLANT': return CI.get('PLANT_' + str(ac[1] if len(ac) > 1 else ''), CI['PASS'])
    if op == 'PICKUP':
        it = ac[1] if len(ac) > 1 else ''
        if it == 'WHEAT': return CI['PICKUP_WHEAT']
        if it == 'FERTILIZER': return CI['PICKUP_FERTILIZER']
        if it in ANIMALS: return CI['PICKUP_ANIMAL']
        return CI['PICKUP_OTHER']
    return CI.get(op, CI['PASS'])
def tile_vec(t, day):
    v = np.zeros(TILE_F, dtype=np.float32)
    if t is None: v[0] = 1; return v
    if t == 'LOCKED': v[1] = 1; return v
    if not isinstance(t, dict): v[0] = 1; return v
    k = t.get('kind')
    if k == 'WEED': v[2] = 1; return v
    if k == 'PLANT':
        v[3] = 1; c = t.get('crop')
        if c in CROPS: v[len(KINDS) + CROPS.index(c)] = 1
        base = len(KINDS) + len(CROPS) + len(ANIMALS)
        v[base + 0] = min(1.0, (day - t.get('planted_day', day)) / 30.0); v[base + 1] = 1.0 if t.get('watered_today') else 0.0
        v[base + 5] = 1.0 if t.get('fertilized_until_day', -1) >= day else 0.0; v[base + 6] = min(1.0, t.get('yield_units', 0) / 6.0); v[base + 7] = min(1.0, t.get('consecutive_unwatered', 0) / 2.0)
        return v
    if k in ('PASTURE', 'COOP'):
        v[4 if k == 'PASTURE' else 5] = 1; an = t.get('animal')
        if an in ANIMALS:
            v[len(KINDS) + len(CROPS) + ANIMALS.index(an)] = 1
            base = len(KINDS) + len(CROPS) + len(ANIMALS)
            v[base + 0] = min(1.0, (day - t.get('placed_day', day)) / 30.0); v[base + 2] = 1.0 if t.get('fed_today') else 0.0; v[base + 3] = 1.0 if t.get('cared_today') else 0.0
            v[base + 4] = 1.0 if t.get('fertilizer_available') else 0.0; v[base + 6] = min(1.0, t.get('yield_units', 0) / 6.0)
        return v
    v[0] = 1; return v
def extract(args):
    path, seat, out = args
    try:
        rep = json.load(open(path, encoding='utf-8')); steps = rep['steps']
    except Exception as e:
        return path, seat, 0, 'load: ' + str(e)[:60]
    X, Y, M = [], [], []
    n_tiles = 10
    for t in range(len(steps) - 1):
        st = steps[t][seat] if isinstance(steps[t][seat], dict) else None
        if not st or not isinstance(st.get('observation'), dict): continue
        o = st['observation']; farms = o.get('farms') or []
        if seat >= len(farms) or not farms[seat]: continue
        f = farms[seat]; priv = o.get('private') or {}
        a = steps[t + 1][seat].get('action') if isinstance(steps[t + 1][seat], dict) else None
        if not isinstance(a, dict): continue
        day, hour = o.get('day', t // 24), o.get('hour', t % 24)
        tiles = f['tiles']
        # 全局特征
        shed = priv.get('shed') or {}; seeds = priv.get('seeds') or {}; invs = priv.get('inventories') or []
        px = (o.get('market') or {}).get('prices') or {}
        shops = (o.get('town') or {}).get('unlocked_shops') or []
        g = [day / 30.0, hour / 24.0, min(1.0, float(f.get('money', 0)) / 100000.0), len(f.get('hands', [])) / 13.0, len(f.get('unlocked_quadrants') or []) / 4.0]
        g += [min(1.0, shed.get(it, 0) / 50.0) for it in ITEMS] + [min(1.0, seeds.get(c, 0) / 40.0) for c in CROPS]
        g += [shops.count(s) / 3.0 for s in SHOPS] + [min(2.0, float(px.get(it, BASE_PX[it])) / BASE_PX[it]) / 2.0 for it in ITEMS]
        # 农场汇总 + 对手汇总
        def summ(tl):
            c = np.zeros(8, dtype=np.float32)
            for row in tl:
                for tt in row:
                    if isinstance(tt, dict):
                        if tt.get('kind') == 'PLANT':
                            cr = tt.get('crop'); idx = {'STRAWBERRY': 0, 'WHEAT': 1, 'MELON': 2}.get(cr, 3); c[idx] += 1
                        elif tt.get('animal'): c[4 + ANIMALS.index(tt['animal'])] += 1 if tt['animal'] in ANIMALS else 0
                        elif tt.get('kind') == 'WEED': c[7] += 1
            return np.minimum(1.0, c / 40.0)
        g = np.array(g, dtype=np.float32); mine = summ(tiles)
        opp = summ(farms[1 - seat]['tiles']) if len(farms) > 1 and farms[1 - seat] else np.zeros(8, dtype=np.float32)
        # 5×5 窗按需构造: 先把整张图向量化
        grid = np.zeros((n_tiles, n_tiles, TILE_F), dtype=np.float32)
        for y in range(n_tiles):
            for x in range(n_tiles):
                grid[y, x] = tile_vec(tiles[y][x] if y < len(tiles) and x < len(tiles[y]) else None, day)
        pad = np.zeros((n_tiles + 2 * R, n_tiles + 2 * R, TILE_F), dtype=np.float32); pad[:, :, 1] = 1.0   # 界外当 LOCKED
        pad[R:R + n_tiles, R:R + n_tiles] = grid
        units = [tuple(f['farmer'])] + [tuple(h) for h in (f.get('hands') or [])]
        acts = [a.get('farmer')] + list(a.get('hands') or [])
        for ui, pos in enumerate(units):
            x0, y0 = int(pos[0]), int(pos[1])
            win = pad[y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1].reshape(-1)
            inv = invs[ui] if ui < len(invs) and isinstance(invs[ui], dict) else {}
            u = np.array([x0 / 9.0, y0 / 9.0, 1.0 if ui == 0 else 0.0, (abs(x0 - 4) + abs(y0 - 4)) / 10.0, ui / 13.0] + [min(1.0, inv.get(it, 0) / 10.0) for it in ITEMS] + [min(1.0, inv.get(an, 0)) for an in ANIMALS], dtype=np.float32)
            X.append(np.concatenate([win, u, g, mine, opp]).astype(np.float16))
            Y.append(label(acts[ui] if ui < len(acts) else None))
            M.append((t, ui, 1 if ui == 0 else 0, len(units)))
    if not X: return path, seat, 0, 'empty'
    ep = os.path.basename(path).split('.')[0]
    np.savez_compressed(os.path.join(out, '%s_%d.npz' % (ep, seat)), X=np.stack(X), y=np.array(Y, dtype=np.int16), meta=np.array(M, dtype=np.int16))
    return path, seat, len(X), None
def main():
    arg = lambda k, d: (sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d)
    lst = arg('--list', '/mnt/d/kaggle/data/bc/train_list.csv'); out = arg('--out', '/mnt/d/kaggle/data/bc/npz'); limit = int(arg('--limit', 0)); procs = int(arg('--procs', 12))
    os.makedirs(out, exist_ok=True)
    rows = list(csv.DictReader(open(lst)))
    if limit: rows = rows[:limit]
    jobs = [(r['path'], int(r['seat']), out) for r in rows if not os.path.exists(os.path.join(out, '%s_%s.npz' % (r['episode_id'], r['seat'])))]
    print('待抽 %d / 名单 %d; 特征维 = 25×%d + 17 + %d + 8 + 8' % (len(jobs), len(rows), TILE_F, 5 + len(ITEMS) + len(CROPS) + len(SHOPS) + len(ITEMS)), flush=True)
    t0 = time.time(); tot = 0; done = 0
    with mp.Pool(procs) as pool:
        for path, seat, n, err in pool.imap_unordered(extract, jobs, chunksize=1):
            done += 1; tot += n
            if err: print('ERR', os.path.basename(path), seat, err, flush=True)
            if done % 20 == 0: print('  %d/%d 完成, 样本 %d, %.0fs' % (done, len(jobs), tot, time.time() - t0), flush=True)
    print('完成 %d 席位, 样本 %d, %.0fs → %s' % (done, tot, time.time() - t0, out))
if __name__ == '__main__':
    main()
