# 双 ABI 一致性检查: 同一 seed 下, 合成确定性市场策略跑满 719 步, 打印终局钱与观测哈希; 分别用 cp311/cp312 解释器跑, 结果必须逐字相同。
# 另做一次 observe -> set_state -> observe 往返, 验证 3.12 下新绑定 set_state 的逐元一致。
import sys, json, hashlib
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1510000
def pol(t, who):
    # 只走市场路径(触发商店抽签/价格/排水), 农场动作 PASS; 两席不同节拍
    mk = []
    if t % 7 == who: mk.append(['BUY_PRODUCT', 'WHEAT', 3 + who])
    if t % 11 == who + 2: mk.append(['SELL', 'WHEAT', 2])
    if t % 13 == who + 4: mk.append(['BUY_PRODUCT', 'MILK', 1])
    return {'farmer': ['PASS'], 'hands': [], 'market': mk}
g = kagsim.Game(seed)
for t in range(719):
    g.step(pol(t, 0), pol(t, 1))
ob = g.observe(0)
h = hashlib.md5(json.dumps(ob, sort_keys=True, default=str).encode()).hexdigest()[:16]
print('py', sys.version.split()[0], 'seed', seed, 'money', ob['farms'][0]['money'], ob['farms'][1]['money'], 'obs_md5', h)
# set_state 往返(在中途状态上做, 更有内容)
g2 = kagsim.Game(seed)
for t in range(300): g2.step(pol(t, 0), pol(t, 1))
o1 = g2.observe(0)
g3 = kagsim.Game(seed); g3.set_state(o1, 0, seed, None)
o3 = g3.observe(0)
same = json.dumps(o1, sort_keys=True, default=str) == json.dumps(o3, sort_keys=True, default=str)
print('set_state roundtrip identical:', same)
