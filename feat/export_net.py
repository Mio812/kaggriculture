# .pt -> .npz(纯 numpy 前向用)。torch Linear 权重是 (out,in), 这里一律转置成 (in,out)。
import sys, numpy as np, torch

src, dst = sys.argv[1], sys.argv[2]
z = torch.load(src, map_location='cpu', weights_only=False)
sd = z['sd']
out = {'gmu': z['gmu'].astype(np.float32), 'gsd': z['gsd'].astype(np.float32),
       'cmu': z['cmu'].astype(np.float32), 'csd': z['csd'].astype(np.float32),
       'NG': np.int64(z['NG']), 'NC': np.int64(z['NC'])}
for tag, keys in (('g', ['g.0', 'g.2']), ('c', ['c.0']), ('h', ['head.0', 'head.2'])):
    for i, k in enumerate(keys):
        out['%s%dW' % (tag, i)] = sd[k + '.weight'].numpy().T.astype(np.float32)
        out['%s%db' % (tag, i)] = sd[k + '.bias'].numpy().astype(np.float32)
np.savez(dst, **out)
print('%s -> %s  NG=%d NC=%d  形状: g0W%s g1W%s c0W%s h0W%s h1W%s' % (
    src, dst, out['NG'], out['NC'], out['g0W'].shape, out['g1W'].shape,
    out['c0W'].shape, out['h0W'].shape, out['h1W'].shape))
