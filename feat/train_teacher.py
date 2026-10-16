# 破局测试: 用【2728-3021 分席位的真实动作】当标签训练同一个指针网络。
#   两臂唯一差别 = 全局特征宽度(49 vs 283)。按【局】切 8:2, 同局不跨集(防泄漏)。
#   候选集是全集(中位 185/均值 306), 不抽负样本 —— 老师数据本来就小。
#   用法: python train_teacher.py <A|B> [epochs]
import os, sys, glob, json, time, re
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(4)
import numpy as np
import torch
import torch.nn as nn

ARM = sys.argv[1]
EPOCHS = int(sys.argv[2]) if len(sys.argv) > 2 else 12
OUT = '/home/mio/kaggriculture/bcdata'
RUN = RL.run_dir('featrun')
DEVC = 'cuda' if torch.cuda.is_available() else 'cpu'
torch.manual_seed(1234)
np.random.seed(1234)

fs = sorted(glob.glob('%s/%sT/*.npz' % (OUT, ARM)))
eps = sorted({re.search(r'g_(\d+)_', os.path.basename(f)).group(1) for f in fs})
rng = np.random.default_rng(7)
perm = rng.permutation(len(eps))
va_eps = {eps[i] for i in perm[:max(1, len(eps) // 5)]}          # 20% 的局做验收
print('[%s] 老师局 %d -> 训练 %d 局 / 验收 %d 局' % (ARM, len(eps), len(eps) - len(va_eps), len(va_eps)))


def load(files):
    Gs, Cs, Ys, Ms = [], [], [], []
    for f in files:
        z = np.load(f)
        Gs.append(z['G']); Ys.append(z['Y']); Ms.append(np.diff(z['off'])); Cs.append(z['C'])
    G = np.concatenate(Gs); Y = np.concatenate(Ys).astype(np.int64)
    M = np.concatenate(Ms).astype(np.int64); C = np.concatenate(Cs)
    off = np.zeros(len(M) + 1, dtype=np.int64); np.cumsum(M, out=off[1:])
    return G, C, off, Y, M


tr_f = [f for f in fs if re.search(r'g_(\d+)_', os.path.basename(f)).group(1) not in va_eps]
va_f = [f for f in fs if re.search(r'g_(\d+)_', os.path.basename(f)).group(1) in va_eps]
G, C, off, Y, M = load(tr_f)
Gv, Cv, offv, Yv, Mv = load(va_f)
NG, NC = G.shape[1], C.shape[1]
print('[%s] 训练 %d 行 / 验收 %d 行, NG=%d, 候选均值 %.0f, %.1f GB'
      % (ARM, len(Y), len(Yv), NG, M.mean(), (C.nbytes + Cv.nbytes) / 1e9), flush=True)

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
        gz = self.g(g).unsqueeze(1).expand(-1, c.shape[1], -1)
        s = self.head(torch.cat([gz, self.c(c)], -1)).squeeze(-1)
        return s.masked_fill(~mask, -1e9)


net = Net(NG, NC).to(DEVC)
opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-5)
gmu_t = torch.tensor(gmu, device=DEVC); gsd_t = torch.tensor(gsd, device=DEVC)
cmu_t = torch.tensor(cmu, device=DEVC); csd_t = torch.tensor(csd, device=DEVC)


def batch(rows, Ga, Ca, offa, Ya, Ma):
    K = int(Ma[rows].max()); B = len(rows)
    cb = np.zeros((B, K, Ca.shape[1]), dtype=np.float16)
    mk = np.zeros((B, K), dtype=bool)
    for i, r in enumerate(rows):
        n = Ma[r]
        cb[i, :n] = Ca[offa[r]:offa[r] + n]; mk[i, :n] = True
    g = (torch.tensor(Ga[rows], device=DEVC) - gmu_t) / gsd_t
    c = (torch.tensor(cb, device=DEVC).float() - cmu_t) / csd_t
    return g, c, torch.tensor(mk, device=DEVC), torch.tensor(Ya[rows], device=DEVC)


@torch.no_grad()
def evaluate(bs=64, keep=None):
    net.eval(); hit = 0
    order = np.argsort(Mv)
    for i in range(0, len(order), bs):
        rows = order[i:i + bs]
        g, c, mk, y = batch(rows, Gv, Cv, offv, Yv, Mv)
        ok = (net(g, c, mk).argmax(1) == y)
        hit += ok.sum().item()
        if keep is not None:
            keep[rows] = ok.cpu().numpy()
    net.train()
    return hit / len(Yv)


BS = 128
n = len(Y)
hist = []
order_tr = np.argsort(M)                       # 同批候选数接近 -> padding 少
for ep in range(EPOCHS):
    blocks = np.array_split(order_tr, max(1, n // BS))
    np.random.shuffle(blocks)
    tl = 0.0; th = 0; tn = 0; te = time.time()
    for rows in blocks:
        if len(rows) < 2:
            continue
        g, c, mk, y = batch(rows, G, C, off, Y, M)
        s = net(g, c, mk)
        loss = nn.functional.cross_entropy(s, y)
        opt.zero_grad(); loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 5.0)
        opt.step()
        tl += loss.item() * len(rows); th += (s.argmax(1) == y).sum().item(); tn += len(rows)
    acc = evaluate()
    hist.append({'ep': ep, 'loss': tl / tn, 'train_top1': th / tn, 'valid_top1': acc})
    print('  ep%d  loss %.4f  train top1 %.4f  **验收 top1 %.4f**  %.0fs'
          % (ep, tl / tn, th / tn, acc, time.time() - te), flush=True)

correct = np.zeros(len(Yv), dtype=bool)
evaluate(keep=correct)
np.save('%s/tcorrect_%s.npy' % (RUN, ARM), correct)
floor = float(np.mean(1.0 / Mv))
res = {'arm': ARM, 'NG': NG, 'n_train': int(n), 'n_valid': int(len(Yv)), 'epochs': EPOCHS,
       'hist': hist, 'best': max(h['valid_top1'] for h in hist), 'last': hist[-1]['valid_top1'],
       'floor_random': floor, 'valid_ncand_mean': float(Mv.mean()),
       'label_hit_rate_note': '0.756 = 老师动作能映射进我方候选集的比例, 是这个数的外层天花板'}
json.dump(res, open('%s/teach_%s.json' % (RUN, ARM), 'w'), indent=1)
torch.save({'sd': net.state_dict(), 'gmu': gmu, 'gsd': gsd, 'cmu': cmu, 'csd': csd,
            'NG': NG, 'NC': NC}, '%s/tnet_%s.pt' % (RUN, ARM))
print('[%s] 老师 top1 最好 %.4f (末轮 %.4f)  随机地板 %.4f' % (ARM, res['best'], res['last'], floor))
