# 指针式打分器: 共享 MLP 打分变长候选集 + softmax。两臂唯一差别 = 全局特征宽度 NG。
#   训练集: 真候选 + 63 个从全集均匀抽的干扰项(64 路)
#   验收集: 候选一个不删的诚实全集(中位 185/均值 306) -> 报【全集 top-1】, 这才是推理时真面对的题
#   用法: python train_ptr.py <A|B> [epochs] [stride]
import os, sys, glob, json, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(4)
import numpy as np
import torch
import torch.nn as nn

ARM = sys.argv[1]
EPOCHS = int(sys.argv[2]) if len(sys.argv) > 2 else 4
STRIDE = int(sys.argv[3]) if len(sys.argv) > 3 else 2
OUT = '/home/mio/kaggriculture/bcdata'
RUN = RL.run_dir('featrun')
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
SEED = 1234
torch.manual_seed(SEED)
np.random.seed(SEED)


def load(sub, stride=1, cap_rows=None):
    fs = sorted(glob.glob('%s/%s/*.npz' % (OUT, sub)))
    assert fs, 'no data in ' + sub
    Gs, Cs, Ys, Ms, Fs = [], [], [], [], []
    for f in fs:
        z = np.load(f)
        off, Y = z['off'], z['Y']
        m = np.diff(off)
        idx = np.arange(0, len(Y), stride)
        Gs.append(z['G'][idx])
        Ys.append(Y[idx])
        Ms.append(m[idx])
        Fs.append(z['nfull'][idx] if 'nfull' in z else m[idx])
        C = z['C']
        Cs.append(np.concatenate([C[off[i]:off[i + 1]] for i in idx]) if stride > 1 else C)
        if cap_rows and sum(len(y) for y in Ys) >= cap_rows:
            break
    G = np.concatenate(Gs); Y = np.concatenate(Ys).astype(np.int64)
    M = np.concatenate(Ms).astype(np.int64); C = np.concatenate(Cs)
    F = np.concatenate(Fs).astype(np.int64)
    off = np.zeros(len(M) + 1, dtype=np.int64); np.cumsum(M, out=off[1:])
    return G, C, off, Y, M, F


t0 = time.time()
G, C, off, Y, M, F = load(ARM, STRIDE)
NG, NC = G.shape[1], C.shape[1]
print('[%s] 训练 %d 行, 候选 %d, NG=%d NC=%d, %.1f GB, %.0fs' % (
    ARM, len(Y), len(C), NG, NC, (G.nbytes + C.nbytes) / 1e9, time.time() - t0), flush=True)
Gv, Cv, offv, Yv, Mv, Fv = load(ARM + 'v', 1)
print('[%s] 验收 %d 行(全集菜单), 候选中位 %d 均值 %.0f max %d' % (
    ARM, len(Yv), int(np.median(Mv)), Mv.mean(), Mv.max()), flush=True)

gmu, gsd = G.mean(0), G.std(0); gsd[gsd < 1e-6] = 1.0
sub = C[np.random.default_rng(0).choice(len(C), min(2_000_000, len(C)), replace=False)].astype(np.float32)
cmu, csd = sub.mean(0), sub.std(0); csd[csd < 1e-6] = 1.0
del sub


class Net(nn.Module):
    def __init__(self, ng, nc, h=256):
        super().__init__()
        self.g = nn.Sequential(nn.Linear(ng, h), nn.ReLU(), nn.Linear(h, 128), nn.ReLU())
        self.c = nn.Sequential(nn.Linear(nc, 128), nn.ReLU())
        self.head = nn.Sequential(nn.Linear(256, h), nn.ReLU(), nn.Linear(h, 1))

    def forward(self, g, c, mask):
        # g [B,NG]  c [B,K,NC]  mask [B,K]
        gz = self.g(g).unsqueeze(1).expand(-1, c.shape[1], -1)
        s = self.head(torch.cat([gz, self.c(c)], -1)).squeeze(-1)
        return s.masked_fill(~mask, -1e9)


net = Net(NG, NC).to(DEV)
opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-5)
gmu_t = torch.tensor(gmu, device=DEV); gsd_t = torch.tensor(gsd, device=DEV)
cmu_t = torch.tensor(cmu, device=DEV); csd_t = torch.tensor(csd, device=DEV)


def batch(rows, Ga, Ca, offa, Ya, Ma):
    K = int(Ma[rows].max())
    B = len(rows)
    cb = np.zeros((B, K, Ca.shape[1]), dtype=np.float16)
    mk = np.zeros((B, K), dtype=bool)
    for i, r in enumerate(rows):
        n = Ma[r]
        cb[i, :n] = Ca[offa[r]:offa[r] + n]
        mk[i, :n] = True
    g = (torch.tensor(Ga[rows], device=DEV) - gmu_t) / gsd_t
    c = (torch.tensor(cb, device=DEV).float() - cmu_t) / csd_t
    return g, c, torch.tensor(mk, device=DEV), torch.tensor(Ya[rows], device=DEV)


@torch.no_grad()
def evaluate(bs=64, keep=None):
    net.eval()
    hit = 0
    order = np.argsort(Mv)                       # 按候选数排序 -> 同批 padding 最小
    for i in range(0, len(order), bs):
        rows = order[i:i + bs]
        g, c, mk, y = batch(rows, Gv, Cv, offv, Yv, Mv)
        ok = (net(g, c, mk).argmax(1) == y)
        hit += ok.sum().item()
        if keep is not None:
            keep[rows] = ok.cpu().numpy()
    net.train()
    return hit / len(Yv)


BS = 512
n = len(Y)
hist = []
for ep in range(EPOCHS):
    perm = np.random.permutation(n)
    tl = 0.0; th = 0; tn = 0; te = time.time()
    for i in range(0, n - BS + 1, BS):
        rows = perm[i:i + BS]
        g, c, mk, y = batch(rows, G, C, off, Y, M)
        s = net(g, c, mk)
        loss = nn.functional.cross_entropy(s, y)
        opt.zero_grad(); loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 5.0)
        opt.step()
        tl += loss.item() * len(rows); th += (s.argmax(1) == y).sum().item(); tn += len(rows)
    acc = evaluate()
    hist.append({'ep': ep, 'loss': tl / tn, 'train_top1_64': th / tn, 'valid_top1_full': acc})
    print('  ep%d  loss %.4f  train top1(64路) %.4f  **验收 top1(全集) %.4f**  %.0fs'
          % (ep, tl / tn, th / tn, acc, time.time() - te), flush=True)

# 逐行判对存盘 -> 两臂配对显著性(McNemar), 行序完全一致所以可直接配对
correct = np.zeros(len(Yv), dtype=bool)
evaluate(keep=correct)
np.save('%s/correct_%s.npy' % (RUN, ARM), correct)
# 机械地板: 全集里瞎猜
floor_rand = float(np.mean(1.0 / Mv))
res = {'arm': ARM, 'NG': NG, 'NC': NC, 'n_train': int(n), 'n_valid': int(len(Yv)),
       'epochs': EPOCHS, 'stride': STRIDE, 'hist': hist,
       'valid_top1_full': hist[-1]['valid_top1_full'], 'best': max(h['valid_top1_full'] for h in hist),
       'floor_random': floor_rand, 'valid_ncand_mean': float(Mv.mean())}
json.dump(res, open('%s/feat_%s.json' % (RUN, ARM), 'w'), indent=1)
torch.save({'sd': net.state_dict(), 'gmu': gmu, 'gsd': gsd, 'cmu': cmu, 'csd': csd,
            'NG': NG, 'NC': NC}, '%s/net_%s.pt' % (RUN, ARM))
print('[%s] 最好验收 top1(全集) %.4f   随机地板 %.4f   -> %s/feat_%s.json'
      % (ARM, res['best'], floor_rand, RUN, ARM))
