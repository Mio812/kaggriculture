# 解包 v48_agent.py 内嵌模块(公开源码, 只读理解): python decode_v48.py → /home/mio/kaggriculture/v48_src/*.py
import re, json, zlib, base64, os, sys
src = open('/home/mio/kaggriculture/dev/v48_agent.py', encoding='utf-8').read()
lines = src.splitlines()
start = next(k for k, l in enumerate(lines) if l.startswith('_V48_MODULES = json.loads'))
frags = []
for l in lines[start + 1:]:
    mm = re.match(r"^\s*'([^']*)'\s*$", l)
    if mm: frags.append(mm.group(1))
    elif frags: break
blob = ''.join(frags)
try:
    mods = json.loads(zlib.decompress(base64.b85decode(blob)))
except Exception as e:
    print('decode failed:', e, 'frags', len(frags), 'blob', len(blob)); sys.exit(1)
os.makedirs('/home/mio/kaggriculture/v48_src', exist_ok=True)
for name, code in mods.items():
    p = '/home/mio/kaggriculture/v48_src/' + name.replace('.', '_') + '.py'
    open(p, 'w', encoding='utf-8').write(code)
    defs = re.findall(r'^(?:def|class) (\w+)', code, flags=re.M)
    print('%-44s %6d 行  %s' % (name, code.count('\n'), ' '.join(defs[:16])))
print('modules:', len(mods))
