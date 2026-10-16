# -*- coding: utf-8 -*-
# 天梯同种子尺(0910):用我方真实天梯对局的【对手录带 + 原局种子】重放任意候选 agent(坐我方原席位), 逐局比钱;
#   kagsim 对固定路线对手可逐美元复现天梯(0910 三局 3/3), 所以「同种子胜场」= 该候选若当时在场会赢几局;再加 K 个新种子看稳健性。
# 用法: NSEED=4 NPROC=8 python intent/ladder_ruler.py <agent.py|path|tape|ENV=..> [...]   (格式同 agent_vs_pool)
import os, sys, json, glob, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import agent_vs_pool as AVP
AN = '/mnt/d/kaggle/data/analysis'
POOL = sorted(f for d in os.environ.get('POOL_DIRS', 'ladder_opp_tapes_mine').split(',') for f in glob.glob(AN + '/' + d + '/*.json'))
if os.environ.get('POOL_FILTER'):                      # 留出:只用这些对手(basename 子串, 逗号分隔)
    _keep = os.environ['POOL_FILTER'].split(',')
    POOL = [p for p in POOL if any(k in os.path.basename(p) for k in _keep)]
if os.environ.get('POOL_EXCLUDE'):                     # 排除这些对手(basename 子串, 逗号分隔)
    _drop = os.environ['POOL_EXCLUDE'].split(',')
    POOL = [p for p in POOL if not any(k in os.path.basename(p) for k in _drop)]
K = int(os.environ.get('NSEED', '4'))
FRESH = [1000003 + 7919 * (i + 9000) for i in range(K)]


def parse(spec):
    parts = spec.split('|')
    path = parts[0]; tape = parts[1] if len(parts) > 1 else ''; env = {}
    for kv in (parts[2] if len(parts) > 2 else '').split(','):
        if '=' in kv:
            k, v = kv.split('=', 1); env[k] = v
    return path, tape, json.dumps(env)


if __name__ == '__main__':
    from multiprocessing import Pool
    specs = sys.argv[1:]
    meta = {p: json.load(open(p)) for p in POOL}
    jobs = []
    for s in specs:
        path, tape, env = parse(s)
        for p in POOL:
            jobs.append((path, tape, env, p, int(meta[p]['seed'])))
            for f in FRESH:
                jobs.append((path, tape, env, p, f))
    t0 = time.time()
    P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=int(os.environ.get('MAXTASKS', '8')))   # 0917: 语料候选缓存随局数增长(~1 GB/包 + 每局), 8 局换子进程防 OOM
    res = P.map(AVP._g, jobs, chunksize=4); P.close(); P.join()
    k = 0
    print('对手池 = 我方天梯对局 %d 局的对面席位(原生席位, 原局种子 + %d 新种子)  [%.0fs]' % (len(POOL), K, time.time() - t0))
    print('%-34s %8s %10s | %8s %8s | 原局实际' % ('候选', '同种子胜', '同种子均差', '新种子胜率', '新种子均差'))
    actual = sum(1 for p in POOL if (meta[p]['opp_bank'] or 0) > (meta[p]['bank'] or 0))
    rows = []
    for s in specs:
        sw = 0; sd = []; fw = 0; fd = []; per = []
        for p in POOL:
            me, op = res[k]; k += 1
            sw += me > op; sd.append(me - op)
            w = 0
            for f in FRESH:
                me2, op2 = res[k]; k += 1
                fw += me2 > op2; fd.append(me2 - op2); w += me2 > op2
            per.append((os.path.basename(p)[:8], (meta[p]['name'] or '')[:10], me > op, w))
        rows.append((s, sw, sum(sd) / max(1, len(sd)), fw / float(max(1, len(POOL) * K)), (sum(fd) / len(fd)) if fd else 0.0, per))
        try:                                                                  # 0919: 逐局结果落盘, 给 verdict.py 做同局配对(不用重跑)
            _tag = os.path.basename(s.split('|')[0]).replace('sub_vT7', '').replace('_tet.py', '').replace('.py', '')
            _pools = os.environ.get('POOL_DIRS', 'ladder_opp_tapes_mine').replace('ladder_opp_tapes_', '').replace(',', '+') + (('_' + os.environ['POOL_FILTER'].replace(',', '+')) if os.environ.get('POOL_FILTER') else '')
            # 按 jobs 的顺序切片(每个 spec: 每个池文件 1 局同种子 + K 局新种子)
            _base = len(POOL) * (1 + K) * specs.index(s); _rec = {}
            for _i, _p in enumerate(POOL):
                _j = _base + _i * (1 + K); _me, _op = res[_j]
                _rec[os.path.basename(_p)] = {'same': _me - _op, 'fresh': [res[_j + 1 + _f][0] - res[_j + 1 + _f][1] for _f in range(K)], 'opp': (meta[_p].get('name') or '')[:16], 'orig': (meta[_p].get('opp_bank') or 0) - (meta[_p].get('bank') or 0)}
            json.dump(_rec, open(AN + '/ruler_%s_%s.json' % (_tag, _pools), 'w'))
        except Exception as _e: print('  (逐局结果落盘失败: %s)' % str(_e)[:80])
    for s, sw, sdm, fwr, fdm, per in sorted(rows, key=lambda r: (-r[1], -r[3])):
        _p = s.split('|'); name = (os.path.basename(_p[1])[:-5] if len(_p) > 1 and _p[1] else os.path.basename(_p[0]))   # 有录带时显示录带名(0914)
        _env = [kv for kv in (_p[2].split(',') if len(_p) > 2 else []) if kv and not kv.startswith('ROUTES_FILE=')]
        _e = ','.join(k.replace('VT7_', '').replace('VX_', '') for k in _env).replace('SELL_FIRST=1,SELL_LEAD=1', 'combo')
        _e = _e.replace('combo,', '').replace('LEAD_XDRAIN=1', 'xd')
        name = (name.replace('dev_vT7.py', 'vT7') + ('+' + _e if _e else ''))[:34]
        print('%-34s %5d/%-2d %+10.0f | %7.1f%% %+8.0f | %d/%d' % (name, sw, len(POOL), sdm, 100 * fwr, fdm, actual, len(POOL)))
        lost = [(n, t, w) for n, t, ok, w in per if not ok]
        if lost:
            print('      同种子输给: ' + ' '.join('%s(%s, 新种子 %d/%d)' % (t, n, w, K) for n, t, w in lost))
