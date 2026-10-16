p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
lines = s.split(NL); n = 0
tail_old = repr("    if _P['chain_first']:")[1:-1]; tail_new = repr("    if _P['end_drop_mode'] == 2 and day >= 29:")[1:-1]
for i, ln in enumerate(lines):
    if ln.startswith('OLD36 = ') or ln.startswith('NEW36 = '):
        assert ln.endswith(tail_old + "'") or ln.endswith(tail_old + '"'), ln[-60:]
        j = ln.rfind(tail_old); lines[i] = ln[:j] + tail_new + ln[j + len(tail_old):]; n += 1
assert n == 2, n
open(p, 'w', encoding='utf-8').write(NL.join(lines)); print('REPS36 anchors retargeted to end_drop block')
v = '/home/mio/kaggriculture/tools/verify_hypothesis.py'; t = open(v, encoding='utf-8').read()
old = "def build(name, base_prior, knobs):" + NL
new = old + "    import subprocess; r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_vN12a.py')], capture_output=True, text=True); assert r.returncode == 0, ('generator failed', r.stdout[-400:], r.stderr[-400:])" + NL
assert t.count(old) == 1; t = t.replace(old, new); open(v, 'w', encoding='utf-8').write(t); print('verify: regenerates vN12a.py first')
