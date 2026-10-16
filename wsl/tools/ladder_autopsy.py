# 天梯实际对局解剖: python ladder_autopsy.py replay.json [--seat 0|1] [--sub ID]
# 同一局(同城同店)里 我方 vs 对手 逐日: 钱 / 雇工 / 牛羊鹅 / 莓麦瓜格 / 地块 / 各品卖单件数 / 浇水-照料-收肥次数; 末尾给「差距汇总」
# 席位: --seat 指定; 否则按 vN12k 的 d0 h0 开局单(牛2 羊2 瓜12 麦7, 无饲料单)自动识别; 识别不了就报错
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv; sys.argv = [sys.argv[0]]   # census_plan 在 import 时解析 argv
import census_plan as CP
sys.argv = _argv
OUR_OPEN = [['BUY_ANIMAL', 'COW', 2], ['BUY_ANIMAL', 'SHEEP', 2], ['BUY_SEED', 'MELON', 12], ['BUY_SEED', 'WHEAT', 7]]
def detect_seat(steps):
    for seat in (0, 1):
        st = steps[0][seat] if isinstance(steps[0][seat], dict) else {}
        a = (st.get('action') or {}).get('market') or []
        nonhire = [m for m in a if m and m[0] != 'HIRE']
        if nonhire[:4] == OUR_OPEN and not any(m and m[0] == 'BUY_PRODUCT' for m in a): return seat
    return None
def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    seat = None; sub = None
    if '--seat' in sys.argv: seat = int(sys.argv[sys.argv.index('--seat') + 1])
    if '--sub' in sys.argv: sub = sys.argv[sys.argv.index('--sub') + 1]
    rep = json.load(open(args[0], encoding='utf-8'))
    steps = rep['steps']
    if seat is None:
        names = (rep.get('info') or {}).get('TeamNames'); names = eval(names) if isinstance(names, str) else (names or [])
        seat = names.index('MioValentine') if 'MioValentine' in names else detect_seat(steps)
    if seat is None: print('席位识别失败(开局单不匹配), 请用 --seat'); sys.exit(2)
    opp = 1 - seat
    meta = {'episode_id': os.path.basename(args[0]).split('.')[0], 'sub': sub or ''}
    ours = CP.extract(rep, seat, dict(meta, seat=seat)); theirs = CP.extract(rep, opp, dict(meta, seat=opp))
    town = ours[0].get('shops', '')
    fin = ((steps[-1][0].get('observation') or {}).get('farms') or [{}, {}])
    print('== %s 席 %d(我) vs 席 %d | 终钱 我 %s 对 %s | 店 %s' % (meta['episode_id'], seat, opp, fin[seat].get('money'), fin[opp].get('money'), town))
    print('day | 我: 钱 工 牛/羊/鹅 莓/麦/瓜 地 | 卖单(上界) 莓/奶/毛/瓜/肥/麦 | 浇/照/收 || 对手: 同列')
    def fmt(r):
        return '%6.0f h%2d %2d/%d/%d %2d/%2d/%2d Q%d | %3d/%3d/%3d/%3d/%3d/%3d | %2d/%2d/%2d' % (
            r.get('money') or 0, r.get('hands_h12') or 0, r.get('n_cow', 0), r.get('n_sheep', 0), r.get('n_goose', 0), r.get('n_strawberry', 0), r.get('n_wheat', 0), r.get('n_melon', 0), r.get('quadrants', 0),
            r.get('sell_strawberry', 0), r.get('sell_milk', 0), r.get('sell_wool', 0), r.get('sell_melon', 0), r.get('sell_fertilizer', 0), r.get('sell_wheat', 0),
            r.get('op_water', 0), r.get('op_care', 0), r.get('op_collect_fertilizer', 0))
    for d in range(30):
        if d in (0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 29):
            print('%3d | %s || %s' % (d, fmt(ours[d]), fmt(theirs[d])))
    # 差距汇总
    gap_day = next((d for d in range(30) if (theirs[d].get('money') or 0) - (ours[d].get('money') or 0) > 3000), None)
    tot = lambda rows, k: sum(r.get(k, 0) or 0 for r in rows)
    items = ['strawberry', 'milk', 'wool', 'egg', 'melon', 'fertilizer', 'wheat']
    sells = [(it, tot(ours, 'sell_' + it), tot(theirs, 'sell_' + it)) for it in items]
    sells.sort(key=lambda x: x[1] - x[2])
    ops = [(k, tot(ours, 'op_' + k), tot(theirs, 'op_' + k)) for k in ('water', 'care', 'collect_fertilizer', 'harvest', 'plant', 'fertilize', 'feed', 'move', 'pass')]
    print('汇总: 钱差首次 >3k 的日: %s | 卖单件数(我/对): %s | 动作(我/对): %s | 雇工费(hires 次): 我 %d 对 %d' % (
        gap_day, '  '.join('%s %d/%d' % (it[:4], a, b) for it, a, b in sells), '  '.join('%s %d/%d' % (k[:4], a, b) for k, a, b in ops), tot(ours, 'hires'), tot(theirs, 'hires')))
    peak = {}
    for seatname, rows in (('我', ours), ('对', theirs)):
        peak[seatname] = (max(r.get('n_cow', 0) + r.get('n_sheep', 0) + r.get('n_goose', 0) for r in rows), max(r.get('n_strawberry', 0) for r in rows), max(r.get('n_wheat', 0) for r in rows), max(r.get('hands_h12', 0) for r in rows))
    print('峰值 畜/莓/麦/工: 我 %s 对 %s' % (peak['我'], peak['对']))
if __name__ == '__main__':
    main()
