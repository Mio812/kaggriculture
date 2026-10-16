# 假设验证(分析流水线第 5 步): python verify_hypothesis.py NAME '{"knob": value, ...}' [--base prior_vN12k.json] [--seeds 48] [--note "..."]
# 把假设写进 /mnt/d/kaggle/data/analysis/hypotheses.json(状态: untested → tested; 结果: 配对均差/SE/更好种子), 用固定店配对尺子跑一次
# 判定: 均差 > +2SE 且更好种子 ≥ 60% ⇒ accepted(候选进新 prior 由人定); 均差 < −2SE ⇒ rejected; 否则 null
# 用法 2: python verify_hypothesis.py --list   列出登记簿; --add NAME '{"knob":v}' "描述/出处"  只登记不跑
import sys, os, json, re, time, subprocess
TOOLS = os.path.dirname(os.path.abspath(__file__)); DEV = '/home/mio/kaggriculture/dev'
REG = '/mnt/d/kaggle/data/analysis/hypotheses.json'
PRIOR_DIR = '/mnt/d/kaggle/data/census'
def load():
    return json.load(open(REG)) if os.path.exists(REG) else []
def save(h):
    os.makedirs(os.path.dirname(REG), exist_ok=True); json.dump(h, open(REG, 'w'), ensure_ascii=False, indent=1)
def build(name, base_prior, knobs):
    import subprocess; r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_vN12a.py')], capture_output=True, text=True); assert r.returncode == 0, ('generator failed', r.stdout[-400:], r.stderr[-400:])
    pri = json.load(open(os.path.join(PRIOR_DIR, base_prior)))
    src = open(os.path.join(DEV, 'vN12a.py'), encoding='utf-8').read()
    m = re.search(r'^_P = (\{.*\})$', src, flags=re.M); P = eval(m.group(1)); P.update(pri['P'])
    V = dict(pri['V'])
    for k, v in knobs.items():
        if k.startswith('V.'): V[k[2:]] = v
        else: P[k] = v
    unknown = [k for k in knobs if not k.startswith('V.') and k not in eval(m.group(1))]
    src = src.replace(m.group(0), '_P = ' + repr(P))
    m2 = re.search(r'^_V = (\{.*\})$', src, flags=re.M); src = src.replace(m2.group(0), '_V = ' + repr(V))
    base_name = base_prior.replace('prior_', '').replace('.json', '')
    open(os.path.join(DEV, 'hyp_%s.py' % name), 'w', encoding='utf-8').write('# hyp_%s = %s + %s\n' % (name, base_name, knobs) + src)
    # 基线也物化一份, 保证同一生成器版本
    srcb = open(os.path.join(DEV, 'vN12a.py'), encoding='utf-8').read()
    Pb = eval(m.group(1)); Pb.update(pri['P'])
    srcb = srcb.replace(m.group(0), '_P = ' + repr(Pb)).replace(m2.group(0), '_V = ' + repr(pri['V']))
    open(os.path.join(DEV, 'hyp_base_%s.py' % base_name), 'w', encoding='utf-8').write('# base %s\n' % base_name + srcb)
    # 冒烟: 两份都必须能跑 30 步(0903: 缺键 KeyError 曾被当成 null 判决)
    import importlib.util, kagsim
    for fn in ('hyp_base_%s.py' % base_name, 'hyp_%s.py' % name):
        spec = importlib.util.spec_from_file_location('smk', os.path.join(DEV, fn)); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); g = kagsim.Game(1)
        for _ in range(30): g.step(mod.agent(g.observe(0)), {'farmer': ['PASS'], 'hands': [], 'market': []})
        assert g.observe(0)['farms'][0]['money'] > 0, fn
    return 'hyp_base_%s.py' % base_name, 'hyp_%s.py' % name, unknown
def main():
    a = sys.argv[1:]
    if not a or a[0] == '--list':
        for h in load(): print('%-14s %-9s %s  %s' % (h['name'], h['status'], h.get('knobs'), (h.get('result') or {}).get('line', '') or h.get('note', '')))
        return
    if a[0] == '--add':
        h = load(); h.append({'name': a[1], 'knobs': json.loads(a[2]), 'note': a[3] if len(a) > 3 else '', 'status': 'untested', 'added': time.strftime('%Y-%m-%d %H:%M')}); save(h); print('登记', a[1]); return
    name = a[0]; knobs = json.loads(a[1])
    base = a[a.index('--base') + 1] if '--base' in a else 'prior_vN12k.json'
    seeds = a[a.index('--seeds') + 1] if '--seeds' in a else '48'
    note = a[a.index('--note') + 1] if '--note' in a else ''
    bfile, cfile, unknown = build(name, base, knobs)
    if unknown: print('⚠️ 未知旋钮(不在 vN12a _P 里):', unknown)
    env = dict(os.environ, PG_FIXED='1', PG_SEEDS=seeds)
    out = subprocess.run(['/home/mio/lz/bin/python', os.path.join(TOOLS, 'paired_gauntlet.py'), bfile, cfile], env=env, capture_output=True, text=True).stdout
    line = next((l for l in out.splitlines() if l.startswith(cfile)), out.strip().splitlines()[-1] if out.strip() else 'ERR')
    mm = re.search(r'配对均差\s+([+-]?\d+)\s+SE\(种子\)\s+(\d+)\s+中位\s+([+-]?\d+)\s+更好种子\s+(\d+)/(\d+)', line)
    res = {'line': line, 'base': base, 'seeds': int(seeds), 'time': time.strftime('%Y-%m-%d %H:%M')}
    status = 'tested'
    if mm:
        mean, se, med, better, n = map(int, mm.groups()); res.update({'mean': mean, 'se': se, 'median': med, 'better': better, 'n': n})
        status = 'accepted' if (mean > 2 * se and better >= 0.6 * n) else ('rejected' if mean < -2 * se else 'null')
    h = load(); ent = next((x for x in h if x['name'] == name), None)
    if ent is None: ent = {'name': name, 'knobs': knobs, 'note': note, 'added': time.strftime('%Y-%m-%d %H:%M')}; h.append(ent)
    ent.update({'status': status, 'result': res, 'knobs': knobs});
    if note: ent['note'] = note
    save(h)
    print(out); print('=> %s: %s' % (name, status))
if __name__ == '__main__':
    main()
