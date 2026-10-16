# -*- coding: utf-8 -*-
# 0914 J0:打包器加 ENGINE=1 / PROBE=1。
#   ENGINE=1:把 engine/kglite_embedded.py 全文以 repr 字符串内嵌, 运行时 exec 进独立命名空间 _KGL(不污染 agent 命名空间);提供 _kg_engine() 惰性加载。
#   PROBE=1:step 0 打印运行时探针(sys.version / platform / numpy / g++ / 内嵌 .so 是否可加载与耗时 / remainingOverageTime),
#            并起后台线程测源码编译路径(耗时), step 1-3 打印每步耗时;全部 try/except, 失败不影响出招。
import ast, re
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
assert 'ENGINE' not in t
old = "_defs = _re.findall(r'^def (\\w+)', txt, _re.M); assert _defs[-1] == 'agent', ('agent 必须是文件里最后一个 callable(Kaggle 取最后一个)', _defs)\n"
new = old + '''
# ---- 0914 J0: 引擎内嵌 + 运行时探针 ----
if flags.get('ENGINE', '0') == '1' or flags.get('PROBE', '0') == '1':
    eng = open(os.path.join(os.environ.get('KAG_ROOT', '/mnt/d/kaggle/kaggriculture'), 'engine', 'kglite_embedded.py'), encoding='utf-8').read()
    head = ["import types as _types, time as _time, sys as _sys, platform as _platform, shutil as _shutil, threading as _threading",
            "_KGL_SRC = %r" % eng,
            "_KGL = None; _KGL_INFO = {}",
            "def _kg_engine():",
            "    global _KGL",
            "    if _KGL is None:",
            "        t0 = _time.time(); m = _types.ModuleType('kglite_embedded'); m.__file__ = '/tmp/kglite_embedded.py'",
            "        exec(_KGL_SRC, m.__dict__); lib, c = m.load(); _KGL_INFO['load_s'] = round(_time.time() - t0, 3); _KGL_INFO['ok'] = lib is not None; _KGL_INFO['log'] = list(m._LOAD_LOG)[-2:]",
            "        _KGL = m",
            "    return _KGL",
            ""]
    txt = '\\n'.join(head) + txt
    if flags.get('PROBE', '0') == '1':
        probe = ["def _kg_probe(obs):",
                 "    try:",
                 "        st = int(obs.get('step', 0))",
                 "        if st == 0:",
                 "            try:",
                 "                import numpy as _np; npv = _np.__version__",
                 "            except Exception as e: npv = 'no numpy: %s' % e",
                 "            m = _kg_engine()",
                 "            print('[probe] py=%s plat=%s numpy=%s gxx=%s engine_ok=%s load_s=%s log=%s overage=%s' % (_sys.version.split()[0], _platform.platform(), npv, _shutil.which('g++'), _KGL_INFO.get('ok'), _KGL_INFO.get('load_s'), _KGL_INFO.get('log'), obs.get('remainingOverageTime')), flush=True)",
                 "            def _bg():",
                 "                try:",
                 "                    import os as _os; _os.environ['KGLITE_FORCE_COMPILE'] = '1'",
                 "                    m2 = _types.ModuleType('kglite_embedded2'); m2.__file__ = '/tmp/kglite_embedded2.py'; exec(_KGL_SRC, m2.__dict__)",
                 "                    t0 = _time.time(); lib2, c2 = m2.load(); print('[probe] compile_path_ok=%s compile_s=%.2f log=%s' % (lib2 is not None, _time.time() - t0, list(m2._LOAD_LOG)[-1:]), flush=True)",
                 "                    _os.environ.pop('KGLITE_FORCE_COMPILE', None)",
                 "                except Exception as e: print('[probe] compile_path_err=%r' % e, flush=True)",
                 "            _threading.Thread(target=_bg, daemon=True).start()",
                 "        if 0 < st <= 3 or st in (24, 144, 719):",
                 "            print('[probe] step=%d overage=%s' % (st, obs.get('remainingOverageTime')), flush=True)",
                 "    except Exception as e:",
                 "        print('[probe] err=%r' % e, flush=True)",
                 ""]
        txt = txt.replace('\\ndef agent(obs, config=None):\\n', '\\n' + '\\n'.join(probe) + '\\ndef agent(obs, config=None):\\n    _kg_probe(obs)\\n', 1)
        assert '_kg_probe(obs)' in txt
    _defs = _re.findall(r'^def (\\w+)', txt, _re.M); assert _defs[-1] == 'agent', _defs
'''
assert old in t; t = t.replace(old, new); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: ENGINE/PROBE added')
