# -*- coding: utf-8 -*-
# 公开 kernel 换代监视(0916 夜, USER「之后要保持更新到最新的频率, 不能落后」)。
#   每次运行: 竞赛 kernel 按 dateRun 取前 40(1 次 API)+ 血统作者各 1 次(默认 ahmedberatozer, nathanjacob);与上次快照比, 报新增/更新;
#   血统作者或标题命中版本词(V\d+ / pipe / round trip / opening / turn one)的 ⇒ 标 ★;AUTO_PULL=1 时拉取(计入日预算, ≤ PULL_CAP 次)并提取 main.py
#   (识别两种内嵌: ahmed 的 SOURCE_BYTES 字节块 / nathan 的 AGENT_GZ_B64 gzip), 与现役底座 diff, 报差异行数与 _OPEN_UNITS 等关键常数。
#   用法: [AUTO_PULL=1] [PULL_CAP=4] [AUTHORS=ahmedberatozer,nathanjacob] python tools/kernel_watch.py   (⛔ 不提交任何东西)
import os, sys, json, csv, io, re, subprocess, datetime, glob, base64, gzip, hashlib, ast
IDX = '/mnt/d/kaggle/data/index'; KDIR = '/mnt/d/kaggle/data/kernels'; DEV = '/home/mio/kaggriculture/dev'
KG = '/home/mio/lz/bin/kaggle'; STATE = IDX + '/kernels_watch_state.json'; LEDGER = IDX + '/api_ledger.jsonl'
AUTHORS = [a for a in os.environ.get('AUTHORS', 'ahmedberatozer,nathanjacob').split(',') if a]
LINEAGE = set(AUTHORS) | {'yhay81', 'prvsiyan', 'aurax7', 'tetsutani', 'alperen5252525', 'degnonguidi', 'lynnsakurai', 'thomastschinkel'}
BASE = os.environ.get('BASE', DEV + '/ext_ahmed45.py')
AUTO_PULL = os.environ.get('AUTO_PULL', '0') == '1'; PULL_CAP = int(os.environ.get('PULL_CAP', '4'))
TOPIC_RE = re.compile(r'kaggri|farm|pipe|shop|market|agent|V\d{2,3}', re.I)   # 0918: 误拉过 CASMI 笔记本 ⇒ 标题/ref 不含赛题词的不拉
VER_RE = re.compile(r'\bV\d{2,3}\b|pipe-?\d|round.?trip|opening|turn.?one|turn 1|first.?turn|sale race|clone', re.I)
ALWAYS = {'tetsutani/demand-preserving-turn-sale-timing'}   # 0929: 现役底盘本尊, 有更新就拉(09-28 17:41 那次更新因标题不含赛题词被漏拉)
TOPIC_RE = re.compile(TOPIC_RE.pattern + r'|sale|timing|ledger|engine|hybrid|harvest|herd', re.I)   # 0929 补赛题词
env = dict(os.environ); env['PYTHONIOENCODING'] = 'utf-8'
if 'KAGGLE_API_TOKEN' not in env:
    try: env['KAGGLE_API_TOKEN'] = open(os.path.expanduser('~/.kaggle/access_token')).read().strip()
    except Exception: pass


def ledger(kind, n=1):
    open(LEDGER, 'a').write(json.dumps({'ts': datetime.datetime.utcnow().isoformat(timespec='seconds'), 'kind': kind, 'n': n}) + '\n')


def pulls_today():
    today = datetime.datetime.utcnow().date().isoformat(); n = 0
    if os.path.exists(LEDGER):
        for ln in open(LEDGER):
            try:
                r = json.loads(ln)
                if r['kind'] == 'kernels_pull' and r['ts'][:10] == today: n += r['n']
            except Exception: pass
    return n


def klist(args):
    p = subprocess.run([KG, 'kernels', 'list', '-v'] + args, capture_output=True, text=True, env=env, timeout=120)
    ledger('kernels_list')
    rows = list(csv.DictReader(io.StringIO(p.stdout)))
    return [r for r in rows if r.get('ref')]


def bind_entry(out_path):
    """0918: Kaggle 取文件最后一个 callable 当 agent(V47/V48/v44y 的附加层不重绑 agent);本地加载器调 .agent ⇒ 提取后显式绑定 agent = 最后一个 callable。"""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location('m_bind', out_path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        cs = [v for k, v in vars(m).items() if callable(v) and getattr(v, '__module__', None) == m.__name__]
        if cs and getattr(m, 'agent', None) is not cs[-1]:
            with open(out_path, 'a', encoding='utf-8', newline='\n') as fh:
                fh.write('\n# 本地加载修正(kernel_watch): Kaggle 取最后一个 callable 当入口\nagent = %s\n' % cs[-1].__name__)
            return ' | 入口绑定 agent = %s' % cs[-1].__name__
        return ' | 入口 agent 即最后 callable' if cs else ''
    except Exception as e:
        return ' | 入口检查失败 %s' % str(e)[:60]


def extract_main(nb_path, out_path):
    r = _extract_main(nb_path, out_path)
    return (r + bind_entry(out_path)) if r else r


def _extract_main(nb_path, out_path):
    nb = json.load(open(nb_path, encoding='utf-8'))
    for c in nb['cells']:
        if c['cell_type'] != 'code': continue
        src = ''.join(c['source'])
        if 'SOURCE_BYTES' in src and 'EXPECTED_MAIN_SHA256' in src:
            tree = ast.parse(src); blob = None; exp = None; b85 = None
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    if node.targets[0].id == 'EXPECTED_MAIN_SHA256': exp = ast.literal_eval(node.value)
                    if node.targets[0].id == 'SOURCE_BYTES' and isinstance(node.value, ast.Call) and node.value.args and isinstance(node.value.args[0], (ast.Tuple, ast.List)): blob = b''.join(ast.literal_eval(e) for e in node.value.args[0].elts)
                    if node.targets[0].id == 'SOURCE_BLOB':                                   # 0921: ahmed V52/V53 格式 zlib+b85, SOURCE_BLOB = ''.join((...))
                        try: b85 = ast.literal_eval(node.value) if not isinstance(node.value, ast.Call) else ''.join(ast.literal_eval(e) for e in node.value.args[0].elts)
                        except Exception: b85 = None
            if blob is None and b85:
                import zlib as _z
                try: blob = _z.decompress(base64.b85decode(b85))
                except Exception: blob = None
            if blob is None: continue
            ok = (exp is None) or hashlib.sha256(blob).hexdigest() == exp
            open(out_path, 'w', encoding='utf-8', newline='\n').write(blob.decode('utf-8').replace('\r\n', '\n')); return 'SOURCE_BYTES/BLOB sha %s' % ('ok' if ok else 'MISMATCH')
        if 'AGENT_B64' in src and 'gzip' in src:                                          # 0921: nathanjacob pipe16 格式 gzip+b64, AGENT_B64 = ("..." "...")
            try:
                tree = ast.parse(src); b64 = None; exp = None
                for node in ast.walk(tree):
                    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                        if node.targets[0].id == 'AGENT_B64': b64 = ast.literal_eval(node.value)
                        if node.targets[0].id == 'EXPECTED_SHA256': exp = ast.literal_eval(node.value)
                if b64:
                    blob = gzip.decompress(base64.b64decode(b64)); ok = (exp is None) or hashlib.sha256(blob).hexdigest() == exp
                    open(out_path, 'w', encoding='utf-8', newline='\n').write(blob.decode('utf-8').replace('\r\n', '\n')); return 'AGENT_B64 sha %s' % ('ok' if ok else 'MISMATCH')
            except Exception: pass
        m = re.search(r"_PAYLOAD\s*=\s*'([A-Za-z0-9+/=]{1000,})'", src)                  # 0921: thomas v13 格式 zlib+b64 单字符串
        if m:
            try:
                import zlib as _z; blob = _z.decompress(base64.b64decode(m.group(1))); e = re.search(r'sha256:\s*([0-9a-f]{64})', src)
                ok = (e is None) or hashlib.sha256(blob).hexdigest() == e.group(1)
                open(out_path, 'w', encoding='utf-8', newline='\n').write(blob.decode('utf-8').replace('\r\n', '\n')); return '_PAYLOAD sha %s' % ('ok' if ok else 'MISMATCH')
            except Exception: pass
        m = re.search(r'AGENT_GZ_B64\s*=\s*"([^"]+)"', src)
        if m:
            blob = gzip.decompress(base64.b64decode(m.group(1))); e = re.search(r"EXPECTED_SHA256\s*=\s*'([0-9a-f]+)'", src)
            ok = (e is None) or hashlib.sha256(blob).hexdigest() == e.group(1)
            open(out_path, 'w', encoding='utf-8', newline='\n').write(blob.decode('utf-8').replace('\r\n', '\n')); return 'AGENT_GZ_B64 sha %s' % ('ok' if ok else 'MISMATCH')
        m = re.search(r"B85_SOURCE\s*=\s*'([^']+)'", src)
        if m:
            blob = gzip.decompress(base64.b85decode(m.group(1))); e = re.search(r"EXPECTED_SHA256\s*=\s*'([0-9a-f]+)'", src)
            ok = (e is None) or hashlib.sha256(blob).hexdigest() == e.group(1)
            open(out_path, 'w', encoding='utf-8', newline='\n').write(blob.decode('utf-8').replace('\r\n', '\n')); return 'B85_SOURCE sha %s' % ('ok' if ok else 'MISMATCH')
        m = re.search(r'%%writefile\s+main\.py\s*\n(.*)', src, re.S)
        if m and len(m.group(1)) > 50000:
            open(out_path, 'w', encoding='utf-8', newline='\n').write(m.group(1).replace('\r\n', '\n')); return 'writefile'
    return None


def diff_base(path):
    if not os.path.exists(BASE): return 'no base'
    p = subprocess.run(['diff', '--strip-trailing-cr', BASE, path], capture_output=True, text=True)
    lines = [l for l in p.stdout.splitlines() if l[:1] in '<>' and not l[1:].lstrip().startswith('#')]
    consts = sorted(set(re.findall(r'^[<>] (_OPEN_UNITS\s*=\s*\S+|_OPEN_FEED_STEP1\s*=\s*\S+|_RACE_HORIZON\w*\s*=\s*\S+|_R37_HORIZON\w*\s*=\s*\S+)', '\n'.join(lines), re.M)))
    return '%d 行代码差异 vs %s%s' % (len(lines), os.path.basename(BASE), (' | 关键常数: ' + '; '.join(consts)) if consts else '')


if __name__ == '__main__':
    now = datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')
    rows = klist(['--competition', 'kaggriculture', '--sort-by', 'dateRun', '--page-size', '40'])
    for a in AUTHORS:
        try: rows += klist(['--user', a, '--sort-by', 'dateRun', '--page-size', '10'])
        except Exception as e: print('  ⚠️ 作者列表失败 %s: %s' % (a, e))
    seen = {}
    for r in rows: seen[r['ref']] = r
    prev = json.load(open(STATE)) if os.path.exists(STATE) else {}
    new, upd = [], []
    for ref, r in seen.items():
        if ref not in prev: new.append(r)
        elif prev[ref].get('lastRunTime') != r.get('lastRunTime'): upd.append(r)
    flag = lambda r: (r['ref'].split('/')[0] in LINEAGE) or bool(VER_RE.search(r.get('title', '')))
    print('==== kernel 监视 %s:列表 %d 条;新增 %d, 更新 %d(上次快照 %s)' % (now, len(seen), len(new), len(upd), prev.get('_ts', '无') if isinstance(prev.get('_ts'), str) else '无'))
    todo = []
    for tag, lst in (('新增', new), ('更新', upd)):
        for r in sorted(lst, key=lambda r: r.get('lastRunTime', ''), reverse=True):
            star = '★' if flag(r) else ' '
            print('  %s %s %-70s %s 票 %s' % (star, tag, r['ref'][:70], r.get('lastRunTime', '')[:16], r.get('totalVotes', '')))
            if r['ref'] in ALWAYS or (flag(r) and TOPIC_RE.search(r['ref'] + ' ' + str(r.get('title', '')))): todo.append(r)
    if AUTO_PULL and todo:
        used = pulls_today(); cap = max(0, min(PULL_CAP, 10 - used))
        print('  自动拉取: 候选 %d, 今日已用 %d/10, 本次上限 %d' % (len(todo), used, cap))
        for r in todo[:cap]:
            d = os.path.join(KDIR, r['ref'].replace('/', '_')); os.makedirs(d, exist_ok=True)
            p = subprocess.run([KG, 'kernels', 'pull', r['ref'], '-p', d], capture_output=True, text=True, env=env, timeout=300); ledger('kernels_pull')
            nbs = glob.glob(d + '/*.ipynb') + glob.glob(d + '/*.py')
            if not nbs: print('    ⚠️ 拉取无文件 %s: %s' % (r['ref'], (p.stdout + p.stderr).strip()[-120:])); continue
            out = os.path.join(DEV, 'ext_%s.py' % r['ref'].replace('/', '_').replace('-', '_')[:60])
            try:
                how = extract_main(nbs[0], out) if nbs[0].endswith('.ipynb') else None
                if how: print('    ✅ %s → %s (%s) | %s' % (r['ref'], os.path.basename(out), how, diff_base(out)))
                else: print('    · %s 拉到 %s, 未识别出内嵌 main.py(手工看)' % (r['ref'], os.path.basename(nbs[0])))
            except Exception as e: print('    ⚠️ 提取失败 %s: %s' % (r['ref'], e))
    st = {ref: {'lastRunTime': r.get('lastRunTime'), 'title': r.get('title'), 'votes': r.get('totalVotes')} for ref, r in seen.items()}; st['_ts'] = now
    json.dump(st, open(STATE, 'w'), ensure_ascii=False, indent=0)
    if any(flag(r) for r in new + upd): print('  ⚠️ 血统/版本类 kernel 有变动 —— 检查是否需要重打包底座'); sys.exit(2)
