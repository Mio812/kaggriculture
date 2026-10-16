# vN13 系候选生成: python mk13.py NAME '{"knob": v, "V.knob": v}' [BASE=vN13a.py] -> dev/_NAME.py (只改 _P/_V 字面量)
import sys, os, re, json
DEV = '/home/mio/kaggriculture/dev'; name = sys.argv[1]; knobs = json.loads(sys.argv[2]); base = sys.argv[3] if len(sys.argv) > 3 else 'vN13a.py'
s = open(os.path.join(DEV, base), encoding='utf-8').read()
mP = re.search(r'^_P = (\{.*\})$', s, flags=re.M); mV = re.search(r'^_V = (\{.*\})$', s, flags=re.M); P = eval(mP.group(1)); V = eval(mV.group(1))
for k, v in knobs.items():
    if k.startswith('V.'): assert k[2:] in V, k; V[k[2:]] = v
    else: assert k in P, k; P[k] = v
s = s.replace(mP.group(0), '_P = ' + repr(P)).replace(mV.group(0), '_V = ' + repr(V))
out = os.path.join(DEV, '_%s.py' % name); open(out, 'w', encoding='utf-8').write(s); print('built', out, knobs)
