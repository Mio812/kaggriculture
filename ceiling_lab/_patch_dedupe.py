p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
lines = open(p).read().split('\n')
# find every "    if elastic:" that is followed by "        M = len(tags); sl = res.x[-M:]"
hits = [i for i in range(len(lines) - 1)
        if lines[i].strip() == 'if elastic:' and 'M = len(tags)' in lines[i + 1]]
print('elastic post-blocks found at lines:', [h + 1 for h in hits])
if len(hits) >= 2:
    start = hits[-1]
    end = start
    while end < len(lines) and not lines[end].startswith('    duals = {}'):
        end += 1
    print('deleting lines', start + 1, '..', end, '->', lines[start:end][:2])
    del lines[start:end]
    open(p, 'w').write('\n'.join(lines))
    print('deduped')
else:
    print('nothing to dedupe')
