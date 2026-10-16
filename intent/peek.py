import json, glob, os
for f in sorted(glob.glob('/mnt/d/kaggle/data/index/*.json')):
    b = os.path.basename(f)
    if b in ('episodes.json', 'versions.json'):
        continue
    try:
        d = json.load(open(f))
    except Exception as e:
        print('###', b, 'ERR', e); continue
    print('###', b, type(d).__name__, (list(d)[:8] if isinstance(d, dict) else len(d)))
    def peek(x, p='', dep=0):
        if dep > 3: return
        if isinstance(x, dict):
            for k in list(x)[:4]: peek(x[k], p + '/' + str(k), dep + 1)
        elif isinstance(x, list):
            print('   ', p, 'list[%d]' % len(x), repr(x[0])[:200] if x else '')
        else:
            print('   ', p, '=', repr(x)[:100])
    peek(d)
    print()
