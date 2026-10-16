# -*- coding: utf-8 -*-
# 0927 h44 = h43 + 第二影子(多版本影子;USER「我觉得可行, 因为最终是要保住牌子」):
#   上限实验:对手真实卖单接入全部排序层, 对 d6 完全镜像的 arsgorynich(四回合预测族)85.9 → 96.9%;对 guru v4 / 旧 tetsutani 只 +1.6 pp。
#   ⇒ 第二影子 = arsgorynich herd-safe-v3(forecast4)。复制现有影子块(_SH → _SH2, _sh_ → _sh2_, 源码 _SH2_SRC), 两个影子各自预测 / 自检;
#   Step1009 影子优先, 它关闭时用第二影子的预测喂 CXD 与各排序层(_SH['pred_mk'])。
#   用法: python tools/patch_multishadow.py <in.py(h43)> <out.py> <第二影子源码 .py>
import sys, io, re, zlib, base64
src, dst, s2src = sys.argv[1], sys.argv[2], sys.argv[3]
s = io.open(src, encoding='utf-8').read(); code2 = io.open(s2src, encoding='utf-8').read(); compile(code2, 'shadow2', 'exec')
i0 = s.index('# ---------------- 对手影子副本(0926, 对手意图) ----------------'); i1 = s.index('\n\ndef agent(obs, config=None):', i0)
blk = s[i0:i1]
cp = blk.replace('SHADOW = True; SH_TOL = 15.0; SH_MIN_OVER = 14.0\n', '')
for a, b in (('_SH', '_SH2'), ('_sh_', '_sh2_'), ("'_v43shadow'", "'_v43shadow2'"), ('_V43_SRC', '_SH2_SRC'),
             ("_z.decompress(_b.b64decode(_SH2_SRC)).decode('utf-8') if _SH2_SRC else open(HYBRID_SRC, encoding='utf-8').read()", "_z.decompress(_b.b64decode(_SH2_SRC)).decode('utf-8')")):
    cp = cp.replace(a, b)
cp = cp.replace('# ---------------- 对手影子副本(0926, 对手意图) ----------------', '# ---------------- 第二影子(0927 h44: 四回合预测族 arsgorynich herd-safe-v3)----------------')
blob = base64.b64encode(zlib.compress(code2.encode('utf-8'), 9)).decode('ascii')
s = s[:i1] + '\n\n\n_SH2_SRC = \'' + blob + '\'\n' + cp + s[i1:]
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("                        _pm = _sh_predict(obs, step); _nsx = _HY['ns']\n",
    "                        _pm = _sh_predict(obs, step); _nsx = _HY['ns']\n"
    "                        try: _pm2 = _sh2_predict(obs, step)                   # 0927 h44: 第二影子(预测族)\n"
    "                        except Exception: _pm2 = None; _sh2_off(step, 'predict-exc')\n"
    "                        if _pm is None: _pm = _pm2\n")
rep("                if SHADOW: _sh_commit(obs, step, _ha)\n",
    "                if SHADOW: _sh_commit(obs, step, _ha); _sh2_commit(obs, step, _ha)\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, '| 第二影子源码', len(code2), 'B → blob', len(blob), 'B')
