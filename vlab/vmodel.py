"""学习型终值函数的推断模块。

    import vmodel
    V = vmodel.load()                      # 或 vmodel.load('/path/to/vmodel_v1.pkl')
    v_me, v_opp = V.predict(obs)           # obs = kagsim g.observe(0)(player-0 视角)
    v_me, v_opp = V.predict(obs, seat=1)   # 天梯坐 1 号位时

返回的是**从该状态到终局的钱增量(value-to-go, 美元)**, 不含当前 money。
规划器接 TV=3 的用法(替代 _terminal_value):
    vm, vo = V.predict(ob, seat)
    val = (f[seat]['money'] + vm) - (f[1-seat]['money'] + vo)
批量: V.predict_many([obs, ...], seat) -> (np.array, np.array)

⚠ 延迟坑: sklearn 的 HistGradientBoostingRegressor.predict 在**单行**上被 OpenMP
线程池开销支配(1 线程 6.8 ms / 4 线程 154 ms, 与树数无关)。所以这里把树导出成扁平数组,
用「所有树在 numpy 里同步下降」的方式自己走 —— 单次 ~0.1 ms, 且与 sklearn 逐位相同。
"""
import os, sys, pickle
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import features as F

DEFAULT = os.path.join(HERE, 'vmodel_v1.pkl')
_CACHE = {}


class FlatTrees:
    """把一个 HistGradientBoostingRegressor 压平成 5 个数组, 单行/批量都不碰 OpenMP。"""
    __slots__ = ('feat', 'thr', 'left', 'right', 'leaf', 'val', 'mgl', 'roots', 'base', 'depth')

    def __init__(self, m):
        feat, thr, left, right, leaf, val, mgl, roots = [], [], [], [], [], [], [], []
        off = 0
        for stage in m._predictors:
            for p in stage:
                n = p.nodes
                assert not n['is_categorical'].any(), '不支持类别型分裂'
                k = len(n)
                feat.append(n['feature_idx'].astype(np.int32))
                thr.append(n['num_threshold'].astype(np.float64))
                left.append(n['left'].astype(np.int32) + off)
                right.append(n['right'].astype(np.int32) + off)
                leaf.append(n['is_leaf'].astype(bool))
                val.append(n['value'].astype(np.float64))
                mgl.append(n['missing_go_to_left'].astype(bool))
                roots.append(off)
                off += k
        self.feat = np.concatenate(feat); self.thr = np.concatenate(thr)
        self.left = np.concatenate(left); self.right = np.concatenate(right)
        self.leaf = np.concatenate(leaf); self.val = np.concatenate(val)
        self.mgl = np.concatenate(mgl)
        self.roots = np.asarray(roots, dtype=np.int32)
        self.base = float(np.asarray(m._baseline_prediction).ravel()[0])
        self.depth = int(max(int(p.nodes['depth'].max()) for stage in m._predictors for p in stage)) + 2
        # ⚠ 循环上界必须是**真实最大深度**(沿最左链下探是低估: 最深路径可能一路向右);
        #    低估会让 cur 停在内部节点上, 把内部节点的 value 当叶值加进去(实测偏差 ~3,000)。

    def one(self, x, clean=False):
        """clean=True: 调用方保证 x 无 NaN(phi 永远不产 NaN), 省一次 isnan。"""
        cur = self.roots
        for _ in range(self.depth):
            act = ~self.leaf[cur]
            if not act.any():
                return self.base + self.val[cur].sum()
            xv = x[self.feat[cur]]
            go_l = (xv <= self.thr[cur]) if clean else ((xv <= self.thr[cur]) | (np.isnan(xv) & self.mgl[cur]))
            cur = np.where(act, np.where(go_l, self.left[cur], self.right[cur]), cur)
        assert self.leaf[cur].all(), '深度上界不足'
        return self.base + self.val[cur].sum()

    def many(self, X, clean=False):
        n = len(X)
        cur = np.tile(self.roots, (n, 1))
        rows = np.arange(n)[:, None]
        for _ in range(self.depth):
            act = ~self.leaf[cur]
            if not act.any():
                return self.base + self.val[cur].sum(1)
            xv = X[rows, self.feat[cur]]
            go_l = (xv <= self.thr[cur]) if clean else ((xv <= self.thr[cur]) | (np.isnan(xv) & self.mgl[cur]))
            cur = np.where(act, np.where(go_l, self.left[cur], self.right[cur]), cur)
        assert self.leaf[cur].all(), '深度上界不足'
        return self.base + self.val[cur].sum(1)


class V:
    __slots__ = ('me', 'opp', 'nf', 'version', 'meta', '_buf', 'sk')

    def __init__(self, blob):
        self.sk = (blob['me'], blob['opp'])          # 原 sklearn 对象(校验/复算用)
        self.me = FlatTrees(blob['me']); self.opp = FlatTrees(blob['opp'])
        self.nf = blob.get('nf', F.NF); self.version = blob.get('version', '?')
        self.meta = blob.get('meta', {})
        assert self.nf == F.NF, 'features.py 与模型不同版本 (%d vs %d)' % (F.NF, self.nf)
        self._buf = np.zeros(F.NF, dtype=np.float32)

    def phi(self, obs, seat=0):
        return F.phi(obs, seat=seat)

    def predict(self, obs, seat=0):
        """obs -> (v_me, v_opp), 单位美元的 value-to-go。"""
        self._buf[:] = 0.0
        F.phi(obs, out=self._buf, seat=seat)
        x = self._buf.astype(np.float64)
        return float(self.me.one(x, True)), float(self.opp.one(x, True))

    def predict_many(self, obs_list, seat=0):
        X = np.zeros((len(obs_list), F.NF), dtype=np.float32)
        for i, o in enumerate(obs_list):
            F.phi(o, out=X[i], seat=seat)
        return self.predict_x(X)

    def predict_x(self, X):
        """已经算好的特征矩阵 (n, NF)。"""
        Xd = np.ascontiguousarray(X, dtype=np.float64)
        return self.me.many(Xd, True), self.opp.many(Xd, True)


def load(path=None):
    path = path or DEFAULT
    if path not in _CACHE:
        with open(path, 'rb') as f:
            _CACHE[path] = V(pickle.load(f))
    return _CACHE[path]


if __name__ == '__main__':
    import time
    sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
    sys.path.insert(0, '/home/mio/kaggriculture/tools')
    import kagsim, grand_arena as GA
    v_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    t_load = time.time()
    v = load(v_path)
    t_load = time.time() - t_load
    print('model %s %s  size %.2f MB  load %.2fs  depth me/opp %d/%d' % (
        v.version, v.meta, os.path.getsize(v_path) / 1e6, t_load, v.me.depth, v.opp.depth))
    a = GA.load_agent('/home/mio/kaggriculture/dev/vN22a.py', 'a')
    b = GA.load_agent('/home/mio/kaggriculture/dev/vF1_r5.py', 'b')
    g = kagsim.Game(1510000)
    obs_list = []
    for t in range(719):
        o = g.observe(0)
        if t % 24 == 0 and 3 <= o['day'] <= 27:
            obs_list.append(o)
        g.step(a.agent(o), b.agent(g.observe(1)))
    fin = g.observe(0)['farms']
    print('真实终局: me %.0f  opp %.0f' % (fin[0]['money'], fin[1]['money']))
    print('%-4s %10s %10s %10s %10s %10s' % ('day', 'money_me', 'V_me', 'pred_fin', 'true_fin', 'err'))
    for o in obs_list[::4]:
        vm, vo = v.predict(o)
        print('%-4d %10.0f %10.0f %10.0f %10.0f %+10.0f' % (o['day'], o['farms'][0]['money'], vm,
                                                            o['farms'][0]['money'] + vm, fin[0]['money'],
                                                            o['farms'][0]['money'] + vm - fin[0]['money']))
    # 与 sklearn 逐位一致性
    Xc = np.stack([F.phi(o) for o in obs_list]).astype(np.float64)
    for nm, ft, sk in (('me', v.me, v.sk[0]), ('opp', v.opp, v.sk[1])):
        d1 = np.abs(ft.many(Xc) - sk.predict(Xc)).max()
        d2 = max(abs(ft.one(x) - p) for x, p in zip(Xc, sk.predict(Xc)))
        print('一致性 %s: 批量 max|Δ| %.3e   单行 max|Δ| %.3e' % (nm, d1, d2))
    o = obs_list[len(obs_list) // 2]
    v.predict(o)
    n = 400
    t0 = time.time()
    for _ in range(n):
        v.predict(o)
    print('单次 predict(obs) 延迟 %.3f ms (含 phi, 两个头)' % ((time.time() - t0) / n * 1000))
    t0 = time.time()
    for _ in range(n):
        F.phi(o)
    print('  其中 phi %.3f ms' % ((time.time() - t0) / n * 1000))
    for B in (8, 32):
        t0 = time.time()
        for _ in range(50):
            v.predict_many([o] * B)
        print('批量 %-3d: %.3f ms/条' % (B, (time.time() - t0) / 50 / B * 1000))
