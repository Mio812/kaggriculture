# PPO 循环训练器: vP0(计划层8旋钮/日) x 真人对手池 x 角斗评判
# 用法: python ppo_train.py [iters=60] [run=run1]
import os, sys, json, time, uuid, random
import numpy as np
import torch
import torch.nn as nn
from concurrent.futures import ProcessPoolExecutor

DEV = '/home/mio/kaggriculture/dev'
ITERS = int(sys.argv[1]) if len(sys.argv) > 1 else 60
RUN = sys.argv[2] if len(sys.argv) > 2 else 'run1'
OUT = '/mnt/d/kaggle/data/ppo/%s' % RUN
os.makedirs(OUT, exist_ok=True)
OPP_POOL = ['vT_kenjo158.py', 'vT_kenjo158.py', 'vPK_iulian_s2821_99k.py',
            'opp_B2_r1503_7535.py', 'opp_B3_r1854_5351.py', 'vP0.py']
OPP_POOL = [o for o in OPP_POOL if os.path.exists(os.path.join(DEV, o))]
N_EP, WORKERS, GAMMA, LAM, CLIP, LR = 256, 14, 0.99, 0.95, 0.2, 3e-4
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'

class Policy(nn.Module):
    def __init__(self):
        super().__init__()
        self.f1 = nn.Linear(16, 32); self.f2 = nn.Linear(32, 8)
        self.logstd = nn.Parameter(torch.full((8,), -1.0))
        self.v1 = nn.Linear(16, 32); self.v2 = nn.Linear(32, 1)
    def mean(self, x): return torch.tanh(self.f2(torch.tanh(self.f1(x))))
    def value(self, x): return self.v2(torch.tanh(self.v1(x))).squeeze(-1)

def save_npz(pol, path):
    np.savez(path, w1=pol.f1.weight.detach().cpu().numpy().T, b1=pol.f1.bias.detach().cpu().numpy(),
             w2=pol.f2.weight.detach().cpu().numpy().T, b2=pol.f2.bias.detach().cpu().numpy(),
             logstd=pol.logstd.detach().cpu().numpy())

def rollout(args):
    wpath, opp, seed, tag, explore = args
    os.environ['KAGGRI_POLICY'] = wpath
    os.environ['KAGGRI_EXPLORE'] = '1' if explore else '0'
    log = '/dev/shm/traj_%s.jsonl' % tag
    os.environ['KAGGRI_LOG'] = log
    os.environ['KAGGRI_EP'] = tag
    if os.path.exists(log): os.remove(log)
    import kagsim, importlib.util
    def _load(path, tag2):
        spec = importlib.util.spec_from_file_location('m_' + tag2, path)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        return m
    _a0 = _load(os.path.join(DEV, 'vP0.py'), 'p0')
    _a1 = _load(os.path.join(DEV, opp), 'p1_' + opp.replace('.', '_'))
    g = kagsim.Game(seed)
    for _t in range(720):
        g.step(_a0.agent(g.observe(0)), _a1.agent(g.observe(1)))
    me = float(g.observe(0)['farms'][0]['money'])
    op = float(g.observe(1)['farms'][1]['money'])
    steps = []
    try:
        for line in open(log):
            steps.append(json.loads(line))
    except Exception:
        pass
    try: os.remove(log)
    except Exception: pass
    return {'steps': steps, 'final': me, 'opp_final': op, 'opp': opp}

def compute_traj(ep):
    obs, act, rew = [], [], []
    st = ep['steps']
    for i, s in enumerate(st):
        obs.append(s['obs']); act.append(s['act'])
        nxt = st[i + 1]['money'] if i + 1 < len(st) else ep['final']
        rew.append((nxt - s['money']) / 2000.0)
    if rew:
        rew[-1] += (ep['final'] - ep['opp_final']) / 10000.0   # 胜负边际奖励(对手感知)
    return obs, act, rew

def main():
    pol = Policy().to(DEVICE)
    opt = torch.optim.Adam(pol.parameters(), lr=LR)
    logf = open(OUT + '/log.txt', 'a')
    def L(msg):
        print(msg, flush=True); logf.write(msg + '\n'); logf.flush()
    L('=== PPO %s: device=%s pool=%s iters=%d ===' % (RUN, DEVICE, OPP_POOL, ITERS))
    for it in range(ITERS):
        wpath = OUT + '/w_cur.npz'
        save_npz(pol, wpath)
        jobs = [(wpath, random.choice(OPP_POOL), 1300000 + it * 977 + i, '%s_%d_%d' % (RUN, it, i), True)
                for i in range(N_EP)]
        with ProcessPoolExecutor(max_workers=WORKERS) as ex:
            eps = list(ex.map(rollout, jobs))
        OBS, ACT, REW, DONE = [], [], [], []
        finals, margins = [], []
        for ep in eps:
            if not ep['steps']: continue
            o, a, r = compute_traj(ep)
            OBS += o; ACT += a; REW += r
            DONE += [0.0] * (len(r) - 1) + [1.0]
            finals.append(ep['final']); margins.append(ep['final'] - ep['opp_final'])
        if not OBS:
            L('iter %d: 无轨迹(全崩?)' % it); continue
        obs_t = torch.tensor(OBS, dtype=torch.float32, device=DEVICE)
        act_t = torch.tensor(ACT, dtype=torch.float32, device=DEVICE)
        rew_t = torch.tensor(REW, dtype=torch.float32, device=DEVICE)
        done_t = torch.tensor(DONE, dtype=torch.float32, device=DEVICE)
        with torch.no_grad():
            val = pol.value(obs_t)
            adv = torch.zeros_like(rew_t); last = 0.0
            for i in range(len(rew_t) - 1, -1, -1):
                nv = 0.0 if done_t[i] > 0.5 else val[i + 1]
                delta = rew_t[i] + GAMMA * nv - val[i]
                last = delta + GAMMA * LAM * (0.0 if done_t[i] > 0.5 else last)
                adv[i] = last
            ret = adv + val
            adv = (adv - adv.mean()) / (adv.std() + 1e-8)
            mean0 = pol.mean(obs_t)
            std0 = pol.logstd.exp()
            lp0 = (-0.5 * (((act_t - mean0) / std0) ** 2) - pol.logstd).sum(-1)
        for _ in range(4):
            idx = torch.randperm(len(obs_t))
            for k in range(0, len(idx), 512):
                b = idx[k:k + 512]
                mean = pol.mean(obs_t[b]); std = pol.logstd.exp()
                lp = (-0.5 * (((act_t[b] - mean) / std) ** 2) - pol.logstd).sum(-1)
                ratio = (lp - lp0[b]).exp()
                pg = -torch.min(ratio * adv[b], ratio.clamp(1 - CLIP, 1 + CLIP) * adv[b]).mean()
                vloss = ((pol.value(obs_t[b]) - ret[b]) ** 2).mean()
                loss = pg + 0.5 * vloss - 0.001 * pol.logstd.mean()
                opt.zero_grad(); loss.backward()
                nn.utils.clip_grad_norm_(pol.parameters(), 1.0)
                opt.step()
        L('iter %d: ep=%d 均钱$%.0f 均差$%+.0f std=%.2f' % (
            it, len(finals), float(np.mean(finals)), float(np.mean(margins)), float(pol.logstd.exp().mean())))
        if (it + 1) % 5 == 0:
            save_npz(pol, OUT + '/w_it%d.npz' % (it + 1))
            evj = [(wpath, 'vT_kenjo158.py', 1900000 + i, 'ev_%s_%d_%d' % (RUN, it, i), False) for i in range(6)]
            with ProcessPoolExecutor(max_workers=6) as ex:
                evs = list(ex.map(rollout, evj))
            w = sum(1 for e in evs if e['final'] > e['opp_final'])
            L('  [评判] vs克隆 %dW-%dL 均差$%+.0f' % (w, len(evs) - w,
              float(np.mean([e['final'] - e['opp_final'] for e in evs]))))
    save_npz(pol, OUT + '/w_final.npz')
    L('DONE')

if __name__ == '__main__':
    main()
