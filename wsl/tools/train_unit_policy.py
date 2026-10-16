# BC 第 2 步(小范围): 训一个单位级动作模型, 用途 = 找错(把顶级脚本的「该做什么」当参照, 对照我们执行器的决策), 不直接替换派工
# 用法: python train_unit_policy.py [--seats 150] [--holdout 30] [--epochs 3] [--out /mnt/d/kaggle/data/bc/unit_mlp.pt]
import sys, os, glob, time, json, random
import numpy as np
import torch, torch.nn as nn
CLASSES = ['PASS', 'NORTH', 'SOUTH', 'EAST', 'WEST', 'WATER', 'HARVEST', 'FERTILIZE', 'DIG', 'BUILD_COOP', 'BUILD_PASTURE', 'FEED', 'COLLECT_FERTILIZER', 'CARE', 'DROP', 'PLACE',
           'PLANT_WHEAT', 'PLANT_CARROT', 'PLANT_TOMATO', 'PLANT_STRAWBERRY', 'PLANT_MELON', 'PICKUP_WHEAT', 'PICKUP_FERTILIZER', 'PICKUP_ANIMAL', 'PICKUP_OTHER']
class MLP(nn.Module):
    def __init__(self, f, h=512, k=len(CLASSES)):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(f, h), nn.GELU(), nn.Dropout(0.1), nn.Linear(h, h // 2), nn.GELU(), nn.Linear(h // 2, k))
    def forward(self, x): return self.net(x)
def load(files):
    Xs, ys = [], []
    for f in files:
        z = np.load(f); Xs.append(z['X']); ys.append(z['y'])
    return np.concatenate(Xs), np.concatenate(ys).astype(np.int64)
def main():
    arg = lambda k, d: (sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d)
    n_seats, n_hold, epochs = int(arg('--seats', 150)), int(arg('--holdout', 30)), int(arg('--epochs', 3))
    out = arg('--out', '/mnt/d/kaggle/data/bc/unit_mlp.pt')
    files = sorted(glob.glob('/mnt/d/kaggle/data/bc/npz/*.npz')); random.Random(7).shuffle(files)
    # 按回放切分(同一局两席位可能都在名单里: 用 episode id 分组防泄漏)
    eps = sorted(set(os.path.basename(f).split('_')[0] for f in files)); random.Random(7).shuffle(eps)
    hold_eps = set(eps[:n_hold]); tr = [f for f in files if os.path.basename(f).split('_')[0] not in hold_eps][:n_seats]; ho = [f for f in files if os.path.basename(f).split('_')[0] in hold_eps]
    Xtr, ytr = load(tr); Xho, yho = load(ho)
    print('训练 %d 文件 %d 样本 | 留出 %d 文件 %d 样本 | 特征 %d' % (len(tr), len(ytr), len(ho), len(yho), Xtr.shape[1]), flush=True)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = MLP(Xtr.shape[1]).to(dev); opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-4)
    # 类权重: 移动/浇水占大头, 用 sqrt 反频率缓和
    cnt = np.bincount(ytr, minlength=len(CLASSES)).astype(np.float64); w = 1.0 / np.sqrt(np.maximum(1, cnt)); w = w / w.mean()
    lossf = nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32, device=dev))
    Xt = torch.tensor(Xtr, dtype=torch.float16); yt = torch.tensor(ytr)
    Xh = torch.tensor(Xho, dtype=torch.float32, device=dev); yh = torch.tensor(yho, device=dev)
    B = 4096; n = len(yt); t0 = time.time()
    for ep in range(epochs):
        model.train(); perm = torch.randperm(n); tot = 0.0
        for i in range(0, n, B):
            idx = perm[i:i + B]; xb = Xt[idx].to(dev, non_blocking=True).float(); yb = yt[idx].to(dev)
            opt.zero_grad(); loss = lossf(model(xb), yb); loss.backward(); opt.step(); tot += loss.item() * len(idx)
        model.eval()
        with torch.no_grad():
            pred = torch.cat([model(Xh[i:i + 65536]).argmax(1) for i in range(0, len(yh), 65536)])
            acc = (pred == yh).float().mean().item()
            per = {}
            for k, c in enumerate(CLASSES):
                m = yh == k
                if m.sum() > 200: per[c] = round((pred[m] == k).float().mean().item(), 2)
        print('epoch %d: loss %.3f | 留出 top1 %.3f | 按类 %s | %.0fs' % (ep, tot / n, acc, per, time.time() - t0), flush=True)
    torch.save({'state': model.state_dict(), 'f': Xtr.shape[1], 'classes': CLASSES}, out)
    print('saved', out)
if __name__ == '__main__':
    main()
