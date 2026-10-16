# -*- coding: utf-8 -*-
# 0914 J0:把 kg_capi.so(base64)与引擎源码(sim.hpp / pyrandom.hpp / kg_capi.cpp)内嵌进 kglite.py ⇒ engine/kglite_embedded.py(单文件可并入提交)。
#   用法: python tools/embed_engine.py [so_path] ;然后 python tools/embed_engine.py --smoke 在干净临时目录里用全新进程验证两条加载路径(内嵌 .so / 源码编译)。
import os, sys, base64, tempfile, subprocess, shutil, json, time
ROOT = '/mnt/d/kaggle/kaggriculture'; ENG = ROOT + '/engine'
SO = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '/home/mio/kaggriculture/engine_build/kg_capi.so'
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim/sim'


def build():
    src = open(ENG + '/kglite.py', encoding='utf-8').read()
    b64 = base64.b64encode(open(SO, 'rb').read()).decode()
    srcs = {'sim.hpp': open(SIM + '/sim.hpp', encoding='utf-8').read(), 'pyrandom.hpp': open(SIM + '/pyrandom.hpp', encoding='utf-8').read(), 'kg_capi.cpp': open(ENG + '/kg_capi.cpp', encoding='utf-8').read()}
    assert "_B64_SO = ''" in src and '_SRC = {}' in src
    out = src.replace("_B64_SO = ''", '_B64_SO = %r' % b64).replace('_SRC = {}', '_SRC = %r' % srcs)
    open(ENG + '/kglite_embedded.py', 'w', encoding='utf-8').write(out)
    print('wrote engine/kglite_embedded.py %.0f KB (so %.0f KB, src %.0f KB)' % (len(out) / 1024, len(b64) / 1024, sum(len(v) for v in srcs.values()) / 1024))


SMOKE = r'''
import os, sys, time, json
t0 = time.time()
import kglite_embedded as kl
lib, C = kl.load()
print('load', 'OK' if lib else 'FAIL', '%.2fs' % (time.time() - t0), kl._LOAD_LOG[-1:] if not lib else '')
if lib:
    P0 = json.load(open(sys.argv[1])); P1 = json.load(open(sys.argv[2]))
    A = kl.encode_tape(P0['tape'], 719, C); B = kl.encode_tape(P1['tape'], 719, C)
    L = kl.Lite(int(P0['seed'])); print('rollout', L.rollout(A, B, 719)[:2], 'expected', (P0['bank'], P1['bank']))
'''


def smoke(force_compile):
    tmp = tempfile.mkdtemp(prefix='kgsmoke_'); shutil.copy(ENG + '/kglite_embedded.py', tmp)
    open(tmp + '/smoke.py', 'w').write(SMOKE)
    env = dict(os.environ); env.pop('KG_CAPI_SO', None)
    if force_compile: env['KGLITE_FORCE_COMPILE'] = '1'
    import glob
    f0 = sorted(glob.glob('/mnt/d/kaggle/data/analysis/tapes_all/*_s0.json'))[0]; f1 = f0[:-8] + '_s1.json'
    r = subprocess.run([sys.executable, 'smoke.py', f0, f1], cwd=tmp, env=env, capture_output=True, text=True, timeout=600)
    print('[%s]' % ('源码编译' if force_compile else '内嵌 .so'), r.stdout.strip(), r.stderr.strip()[-300:])
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    if '--smoke' in sys.argv:
        smoke(False); smoke(True)
    else:
        build()
