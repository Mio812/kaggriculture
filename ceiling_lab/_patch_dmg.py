p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()
old = """            for withme in (False, True):
                inv2 = float(mkt.I0); co = cm2 = 0.0; acc = 0.0
                for d in range(NDAY):
                    inv2 -= mkt.DRAIN_BY_DAY[d][it]
                    co += od[d]; no = int(co); co -= no
                    nm = 0
                    if withme:
                        cm2 += md[d]; nm = int(cm2); cm2 -= nm"""
new = """            for withme in (False, True):
                inv2 = float(mkt.I0); co = cm2 = cb2 = 0.0; acc = 0.0
                for d in range(NDAY):
                    inv2 -= mkt.DRAIN_BY_DAY[d][it]
                    if withme:
                        cb2 += bd[d]; nb2 = int(cb2); cb2 -= nb2
                        inv2 -= nb2          # our purchases pull inventory DOWN too
                    co += od[d]; no = int(co); co -= no
                    nm = 0
                    if withme:
                        cm2 += md[d]; nm = int(cm2); cm2 -= nm"""
assert old in s
s = s.replace(old, new)
open(p, 'w').write(s)
print('patched damage accounting to include our purchases')
