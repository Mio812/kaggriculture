# 维护 vN11p 默认值与普查先验: 默认 reserve_days=30(= 旧「按终局预留」, 保证现任行为不变), 先验用 3; 先验补齐所有旋钮键
import re, json
p = '/home/mio/kaggriculture/dev/vN11p.py'
s = open(p, encoding='utf-8').read()
m = re.search(r"^_P = (\{.*\})$", s, flags=re.M)
P = eval(m.group(1))
P['reserve_days'] = 30
s = s.replace(m.group(0), '_P = ' + repr(P))
open(p, 'w', encoding='utf-8').write(s)
V = eval(re.search(r"^_V = (\{.*\})$", s, flags=re.M).group(1))
pri_path = '/mnt/d/kaggle/data/census/prior_F1.json'
pri = json.load(open(pri_path))
PP = dict(P)
PP.update(pri['P'])
PP['reserve_days'] = 3
pri['P'] = PP
pri['V'] = V
pri['note'] = 'F1 霸权家族普查中位开局 + 时间感知棚位预留(3 天) + vN10c 派工估值; 其余旋钮 = 现行默认; 供 param_search --init'
json.dump(pri, open(pri_path, 'w'), ensure_ascii=False, indent=1)
print('vN11p default reserve_days=30; prior keys P=%d V=%d' % (len(PP), len(V)))
