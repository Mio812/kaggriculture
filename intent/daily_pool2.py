# -*- coding: utf-8 -*-
# 从【官方每日精英包】建池 —— 取代 roll_pool.py 的「索引+parquet 自己筛」路线。
#
# 为什么换源(0910 实测):
#   官方日包 kaggle/kaggriculture-episodes-YYYY-MM-DD 不是全量, 是当天评分最高的一批对局。
#   09-07 那包 663 局, 【两人中较弱者】的对局时 rating 最低 2726 / 中位 2813。
#   而我自己从 episodes.csv + parquet 筛出来的 top100 池, 对局时 rating 只有 2404-2759(中位 2502)。
#   ⇒ 官方日包门槛更高, 且是【对局当时】的分, 天然满足「巅峰语境」, 不必靠榜面排名反推。
#   ⛔ 日包的 episode 不在第三方索引 episodes.csv 里(id 段更新) => 不依赖它, 元数据从回放文件头读。
#
# 建池规则(USER 0910 两条硬规矩):
#   ① 滚动窗口: 只用最近 WIN_DAYS 天的日包
#   ② 只要高分: manifest 的 min_score = 该局【较弱一方】的对局时 rating, 再叠一道 MIN_SCORE 下限
#   ③ 每队限额保多样性
#
# ⛔ 抽带一律 steps[t+1](0910 逐字节验证 40/40, 见 RUNS 0910j)。
# ⛔ 录带只能放回原生席位(农田 LOCKED 区镜像)。
import os, sys, json, csv, glob, re, collections, time

DAILY = '/mnt/d/kaggle/data/daily'
IDX = '/mnt/d/kaggle/data/index'
AN = '/mnt/d/kaggle/data/analysis'
OUT = os.environ.get('POOL_OUT', AN + '/ladder_opp_tapes_elite')   # 0924: 新池写新目录, 不覆盖旧 elite

WIN_DAYS = int(os.environ.get("WIN_DAYS", "6"))   # 0924: 可由环境覆盖(USER: 两天足够换人群)
MIN_SCORE = 2700      # 闸A 巅峰语境: 该局较弱一方的【对局当时】rating 下限
TOP_RANK = 100        # 闸B 现役强度: 该席位的队【当前】天梯排名(USER:「去定前一百名的数据」)
RANK_FALLBACK = 300   # 若前 100 名的队数不够 MIN_TEAMS, 放宽到这里(并大声报出来)
MIN_TEAMS = 20
MIN_DAYS = int(os.environ.get('MIN_DAYS', '3'))   # 0924: 可覆盖(两天窗口时设 2);闸C 稳定性: 队必须在窗口的 >=3 天日包里都出现(USER:「稳定能在金牌区或前一百」)
PER_TEAM = 5
PER_TEAM_DAY = 2      # 同一队同一天最多几条, 逼开局面多样性
LIMIT = 150

# 为什么两道闸都要(0911 实测):
#   只看【对局时分数】选出来的队, 当前排名中位 #686、最差 #5096, 前 100 名只占 10/38 ——
#   天梯人群每天在变强(实测 2650-2800 档 +100~150 分/天), 固定 agent 的分会往下掉,
#   所以「当时 2900」不等于「现在还强」。反过来只看当前排名又会收进他们的爬分期虐菜局。
#   两道闸的交集: 窗口内 2,246 席位 / 30 支队, 逐日分布均匀。


def head_meta(fp, nbytes=200000):
    """只读文件头: info(TeamNames/seed) 与 rewards。整局 JSON 有 32MB, 不能全解析。"""
    with open(fp, 'rb') as fh:
        head = fh.read(nbytes).decode('utf-8', 'ignore')

    def grab(key, op, cl):
        i = head.find('"%s":' % key)
        if i < 0:
            return None
        j = head.find(op, i)
        if j < 0:
            return None
        depth = 0
        for k in range(j, len(head)):
            if head[k] == op:
                depth += 1
            elif head[k] == cl:
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(head[j:k + 1])
                    except Exception:
                        return None
        return None
    info = grab('info', '{', '}')
    rew = grab('rewards', '[', ']')
    return info, rew


def _scan(args):
    ep, day, minsc = args
    fp = os.path.join(DAILY, '%s.json' % ep)
    if not os.path.exists(fp):
        return None
    info, rew = head_meta(fp)
    if not info or not rew or len(rew) < 2:
        return None
    nm = info.get('TeamNames') or []
    if len(nm) < 2 or info.get('seed') is None:
        return None
    return (ep, day, minsc, int(info['seed']), nm[0], nm[1], float(rew[0]), float(rew[1]))


def _mk(args):
    ep, seat, name, seed, bank, obank, day, minsc = args
    try:
        d = json.load(open(os.path.join(DAILY, '%s.json' % ep)))
    except Exception:
        return None
    st = d.get('steps') or []
    if len(st) < 720:
        return None
    tape = []
    for i in range(719):
        a = st[i + 1][seat].get('action')     # ⛔ t+1: 回放里 action 是【产生】该观测的动作
        if not isinstance(a, dict):
            return None
        tape.append({'farmer': a.get('farmer') or ['PASS'],
                     'hands': list(a.get('hands') or []),
                     'market': list(a.get('market') or [])})
    json.dump({'ep': ep, 'seed': seed, 'name': name, 'seat': seat,
               'rating': minsc, 'bank': bank, 'opp_bank': obank,
               'won': 1 if bank > obank else 0, 'min_score': minsc, 'day': day, 'tape': tape},
              open(os.path.join(OUT, '%s_s%d.json' % (ep, seat)), 'w'))
    return ep, name, minsc, day


if __name__ == '__main__':
    from multiprocessing import Pool
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)

    man = []
    for f in sorted(glob.glob(DAILY + '/manifests/m_*.csv'))[-WIN_DAYS:]:
        day = os.path.basename(f)[2:12]
        for r in csv.DictReader(open(f, encoding='utf-8')):
            man.append((r['episode_id'], day, float(r['min_score'])))
    days = sorted(set(x[1] for x in man))
    print('日包窗口 %s(%d 天),共 %d 局' % (' '.join(days), len(days), len(man)), flush=True)

    used = set()
    for dd in glob.glob(AN + '/ladder_opp_tapes*'):
        if dd.endswith('_elite'):
            continue
        for f in glob.glob(dd + '/*.json'):
            used.add(os.path.basename(f).split('_')[0])
    man = [x for x in man if x[0] not in used and x[2] >= MIN_SCORE]
    print('过 min_score>=%d 且未入既有池: %d 局' % (MIN_SCORE, len(man)), flush=True)

    P = Pool(12, maxtasksperchild=200)
    meta = [x for x in P.map(_scan, man) if x]
    P.close(); P.join()
    print('文件头元数据读到 %d 局  [%.0fs]' % (len(meta), time.time() - t0), flush=True)

    lbf = IDX + '/leaderboard_latest.json'
    if not os.path.exists(lbf):
        lbf = IDX + '/leaderboard_0908.json'
    lbj = json.load(open(lbf))
    lb = {t['team']: t for t in lbj['teams']}
    print('榜面快照 %s UTC(%s)' % (lbj.get('snapshot', '?'), os.path.basename(lbf)), flush=True)

    cand = []
    for ep, day, minsc, seed, n0, n1, r0, r1 in meta:
        for s, (nm, bk, obk) in enumerate(((n0, r0, r1), (n1, r1, r0))):
            e = lb.get(nm)
            cand.append((e['rank'] if e else 10 ** 9, minsc, ep, s, nm, seed, bk, obk, day))

    # 闸C 稳定性(USER 0911:「我要的是【稳定】能在金牌区或前一百的数据」):
    #   队必须在窗口的 >=MIN_DAYS 天里都出现在【官方精英日包】中。
    #   日包本身就是当天评分最高的一批局, 所以「多天都在包里」= 多天都在金牌区, 不是一次性高分。
    byteam = collections.defaultdict(set)
    for c in cand:
        byteam[c[4]].add(c[8])
    stable = set(nm for nm, ds in byteam.items() if len(ds) >= MIN_DAYS)
    print('  闸C 稳定性: %d/%d 支队在 >=%d 天的日包里都出现'
          % (len(stable), len(byteam), MIN_DAYS), flush=True)
    cand = [c for c in cand if c[4] in stable]

    cut = TOP_RANK
    if len(set(c[4] for c in cand if c[0] <= cut)) < MIN_TEAMS:
        n = len(set(c[4] for c in cand if c[0] <= cut))
        cut = RANK_FALLBACK
        print('  ⚠️ 当前前 %d 名在窗口里只有 %d 支队(<%d), 放宽到前 %d 名'
              % (TOP_RANK, n, MIN_TEAMS, cut), flush=True)
    cand = [c for c in cand if c[0] <= cut]
    cand.sort(key=lambda x: (x[0], -x[1]))     # 现役排名优先, 同队内取对局时分最高的
    per = collections.Counter(); perday = collections.Counter(); pick = []
    for rank, minsc, ep, s, nm, seed, bk, obk, day in cand:
        if per[nm] >= PER_TEAM or perday[(nm, day)] >= PER_TEAM_DAY:
            continue
        per[nm] += 1; perday[(nm, day)] += 1
        pick.append((ep, s, nm, seed, bk, obk, day, minsc))
        if len(pick) >= LIMIT:
            break
    print('  闸B 当前排名<=%d: %d 席位 / %d 支队'
          % (cut, len(cand), len(set(c[4] for c in cand))), flush=True)
    print('限额后(每队≤%d): %d 条待建, min_score %.0f~%.0f'
          % (PER_TEAM, len(pick), min(c[7] for c in pick), max(c[7] for c in pick)), flush=True)

    P = Pool(8, maxtasksperchild=1)
    made = [x for x in P.map(_mk, pick) if x]
    P.close(); P.join()

    sc = sorted(x[2] for x in made)
    names = sorted(set(x[1] for x in made))
    ranks = sorted(lb[n]['rank'] for n in names if n in lb)
    print()
    print('=' * 80)
    print('精英池: %d 条录带 / %d 个对手  [%.0fs]' % (len(made), len(names), time.time() - t0))
    print('   较弱方对局时 rating: min %.0f  中位 %.0f  max %.0f' % (sc[0], sc[len(sc) // 2], sc[-1]))
    print('   逐日: %s' % dict(sorted(collections.Counter(x[3] for x in made).items())))
    if ranks:
        print('   这些队当前天梯排名: 最好 #%d  中位 #%d  最差 #%d;前 100 名 %d/%d,榜上查得到 %d/%d'
              % (ranks[0], ranks[len(ranks) // 2], ranks[-1],
                 sum(1 for r in ranks if r <= 100), len(ranks), len(ranks), len(names)))
    print('   落地: %s' % OUT)
