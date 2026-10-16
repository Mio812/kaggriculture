# 0926 核对: 哪些路线 id 在 d27(END_STEP)被执行层切到 route 2, 而再选 rollout 用的是整带(评估/执行不一致的候选集合)
import sys, importlib.util
spec = importlib.util.spec_from_file_location("m", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m._corpus_load()
R = m.ROUTES; ids = sorted(R.keys()) if isinstance(R, dict) else list(range(len(R)))
print("ROUTES 数", len(ids), "| id 范围", ids[:5], "...", ids[-5:])
print("NOSWITCH(非语料)", sorted(x for x in m.NOSWITCH if x < 10000))
print("语料 id 数", sum(1 for x in m.NOSWITCH if x >= 10000))
bad = [r for r in ids if r >= 13 and r not in m.NOSWITCH]
print("rid>=13 且不在 NOSWITCH(评估整带、执行切 route 2):", bad)
