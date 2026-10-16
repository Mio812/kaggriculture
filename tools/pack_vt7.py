# -*- coding: utf-8 -*-
# 把 dev_vT7.py + 路线 JSON 打成单文件提交版(路线内嵌 zlib+base64;env 开关固化)。用法: python tools/pack_vt7.py <routes.json> <out.py> [SELL_LEAD=0] [SELL_FIRST=0]
import sys, json, os, zlib, base64
routes_path, out_path = sys.argv[1], sys.argv[2]
flags = dict(kv.split('=', 1) for kv in sys.argv[3:])
src = open(os.path.join(os.environ.get('KAG_ROOT', '/mnt/d/kaggle/kaggriculture'), 'dev_vT7.py'), encoding='utf-8').read()
R = json.load(open(routes_path))
blob = base64.b64encode(zlib.compress(json.dumps(R, separators=(',', ':')).encode('utf-8'), 9)).decode('ascii')
out = []
for ln in src.split('\n'):
    if ln.startswith("_R = json.load(open(os.environ['ROUTES_FILE']))"):
        out.append('import zlib, base64')
        out.append("_R = json.loads(zlib.decompress(base64.b64decode(%r)).decode('utf-8'))   # 内嵌 %d 条路线 + %d 条店序表(来源见 source 字段)" % (blob, len(R['routes']), len(R['table'])))
    elif ln.startswith("SELL_LEAD = os.environ.get('VT7_SELL_LEAD'"):
        out.append('SELL_LEAD = %s' % ('True' if flags.get('SELL_LEAD', '0') == '1' else 'False'))
    elif ln.startswith("SELL_FIRST = os.environ.get('VT7_SELL_FIRST'"):
        out.append('SELL_FIRST = %s' % ('True' if flags.get('SELL_FIRST', '0') == '1' else 'False'))
    elif ln.startswith("TOM_STEP = int(_R.get('tom_step'"):
        out.append("TOM_STEP = int(_R.get('tom_step', 432)); TOM_MIN_PF = %d; TOM_MIN_MONEY = %.1f" % (int(flags.get('TOM_MIN_PF', '3')), float(flags.get('TOM_MIN_MONEY', '12000'))))
    elif 'VT7_TABLE_FILE' in ln:
        continue                                                    # 表已随 _R 内嵌, 覆盖开关不打包
    elif ln.startswith("LEAD_XDRAIN = os.environ.get('VT7_LEAD_XDRAIN'"):
        out.append('LEAD_XDRAIN = %s' % ('True' if flags.get('LEAD_XDRAIN', '0') == '1' else 'False'))
    elif ln.startswith("LEAD_N = int(os.environ.get('VT7_LEAD_N'"):
        out.append('LEAD_N = %d' % int(flags.get('LEAD_N', '1')))
    elif ln.startswith("SAT = os.environ.get('VT7_SAT'"):
        out.append('SAT = %s' % ('True' if flags.get('SAT', '0') == '1' else 'False'))
    elif ln.startswith("SAT_MIN_NET = float(os.environ.get('VT7_SAT_MIN_NET'"):
        out.append('SAT_MIN_NET = %.1f; SAT_RESERVE = %.1f' % (float(flags.get('SAT_MIN_NET', '2000')), float(flags.get('SAT_RESERVE', '6000'))))
    elif ln.startswith("SAT_STARTS = [int(x) for x in os.environ.get('VT7_SAT_STARTS'"):
        out.append('SAT_STARTS = [%s]' % flags.get('SAT_STARTS', '14,16,18'))
    elif ln.startswith("SAT_CROPS = os.environ.get('VT7_SAT_CROPS'"):
        out.append('SAT_CROPS = %r' % flags.get('SAT_CROPS', 'TOMATO').split(','))
    elif ln.startswith("SAT_FORCE = os.environ.get('VT7_SAT_FORCE'"):
        out.append("SAT_FORCE = ''")
    elif ln.startswith("SAT_MODE = os.environ.get('VT7_SAT_MODE'"):
        out.append('SAT_MODE = %r' % flags.get('SAT_MODE', 'land'))
    elif ln.startswith("SAT_TAKEOVER_COST = float(os.environ.get('VT7_SAT_TAKEOVER_COST'"):
        out.append('SAT_TAKEOVER_COST = %.1f' % float(flags.get('SAT_TAKEOVER_COST', '2000')))
    elif ln.startswith("SAT_ROUTE_SELLS = os.environ.get('VT7_SAT_ROUTE_SELLS'"):
        out.append('SAT_ROUTE_SELLS = %s' % ('True' if flags.get('SAT_ROUTE_SELLS', '1') == '1' else 'False'))
    elif ln.startswith("SAT_FUTURE_SHOPS = os.environ.get('VT7_SAT_FUTURE_SHOPS'"):
        out.append('SAT_FUTURE_SHOPS = %s' % ('True' if flags.get('SAT_FUTURE_SHOPS', '1') == '1' else 'False'))
    elif ln.startswith("SAT_EFF = float(os.environ.get('VT7_SAT_EFF'"):
        out.append('SAT_EFF = %.2f' % float(flags.get('SAT_EFF', '0.85')))
    elif ln.startswith("ECO = os.environ.get('VT7_ECO'"):
        out.append('ECO = %s' % ('True' if flags.get('ECO', '0') == '1' else 'False'))
    elif ln.startswith("ECO_FEED_PX = float(os.environ.get('VT7_ECO_FEED_PX'"):
        out.append('ECO_FEED_PX = %.1f' % float(flags.get('ECO_FEED_PX', '15')))
    elif ln.startswith("ECO_FERT_K = float(os.environ.get('VT7_ECO_FERT_K'"):
        out.append('ECO_FERT_K = %.1f' % float(flags.get('ECO_FERT_K', '3')))
    elif ln.startswith("TOMBLOCK = os.environ.get('VT7_TOMBLOCK'"):
        out.append('TOMBLOCK = %s' % ('True' if flags.get('TOMBLOCK', '0') == '1' else 'False'))
    elif ln.startswith("TB_MIN_DEF = int(os.environ.get('VT7_TB_MIN_DEF'"):
        out.append('TB_MIN_DEF = %d' % int(flags.get('TB_MIN_DEF', '0')))
    elif ln.startswith("FERTBLOCK = os.environ.get('VT7_FERTBLOCK'"):
        out.append('FERTBLOCK = %s' % ('True' if flags.get('FERTBLOCK', '0') == '1' else 'False'))
    elif ln.startswith("FB_DAYS = (12, 28); FB_MIN_NET"):
        out.append('FB_DAYS = (12, 28); FB_MIN_NET = %.1f; FB_MAX_TILES = %d; FB_FERT_W = %.2f; FB_MAX_HIRE = %d' % (float(flags.get('FB_MIN_NET', '60')), int(flags.get('FB_MAX_TILES', '12')), float(flags.get('FB_FERT_W', '1.0')), int(flags.get('FB_MAX_HIRE', '150'))))
    elif ln.startswith("HYBRID = os.environ.get('VT7_HYBRID'"):
        out.append('HYBRID = %s' % ('True' if flags.get('HYBRID', '0') == '1' else 'False'))
    elif ln.startswith("SEBLOCK = os.environ.get('VT7_SEBLOCK'"):
        out.append('SEBLOCK = %s' % ('True' if flags.get('SEBLOCK', '0') == '1' else 'False'))
    elif ln.startswith("SE_DAY = int(os.environ.get('VT7_SE_DAY'"):
        out.append("SE_DAY = %d; SE_CROP = %r; SE_TILES = %d" % (int(flags.get('SE_DAY', '12')), flags.get('SE_CROP', 'MELON'), int(flags.get('SE_TILES', '15'))))
    elif ln.startswith("SE_RESERVE = float(os.environ.get('VT7_SE_RESERVE'"):
        out.append("SE_RESERVE = %s; SE_SELL_BATCH = %d; SE_HARVEST_PER_DAY = %d" % (float(flags.get('SE_RESERVE', '5000')), int(flags.get('SE_SELL_BATCH', '8')), int(flags.get('SE_HARVEST_PER_DAY', '5'))))
    elif ln.startswith("HY_OPEN_STEP0 = os.environ.get('VT7_HY_OPEN_STEP0'"):
        out.append('HY_OPEN_STEP0 = %r' % flags.get('HY_OPEN_STEP0', ''))
    elif ln.startswith("HY_OPEN_ATTACK = int(os.environ.get('VT7_HY_OPEN_ATTACK'"):
        out.append('HY_OPEN_ATTACK = %d' % int(flags.get('HY_OPEN_ATTACK', '-1')))
    elif ln.startswith("J1C_NOCHURN = int(os.environ.get('VT7_J1C_NOCHURN'"):
        out.append('J1C_NOCHURN = %d' % int(flags.get('J1C_NOCHURN', '0')))
    elif ln.startswith("HY_FEEDGUARD = int(os.environ.get('VT7_HY_FEEDGUARD'"):
        out.append('HY_FEEDGUARD = %d' % int(flags.get('HY_FEEDGUARD', '0')))
    elif ln.startswith("J1C_CAREMIN = float(os.environ.get('VT7_J1C_CAREMIN'"):
        out.append('J1C_CAREMIN = %.2f' % float(flags.get('J1C_CAREMIN', '0')))
    elif ln.startswith("J1C_COWCAP = int(os.environ.get('VT7_J1C_COWCAP'"):
        out.append('J1C_COWCAP = %d' % int(flags.get('J1C_COWCAP', '0')))
    elif ln.startswith("J1C_OPPKEY = os.environ.get('VT7_J1C_OPPKEY'"):
        out.append('J1C_OPPKEY = %s' % ('True' if flags.get('J1C_OPPKEY', '0') == '1' else 'False'))
    elif ln.startswith("HY_OFF2 = os.environ.get('VT7_HY_OFF2'"):
        out.append('HY_OFF2 = %r' % flags.get('HY_OFF2', ''))
    elif ln.startswith("HY_ADV_LOOK = int(os.environ.get('VT7_HY_ADV_LOOK'"):
        out.append('HY_ADV_LOOK = %d' % int(flags.get('HY_ADV_LOOK', '-1')))
    elif ln.startswith("HY_OPEN_UNITS = int(os.environ.get('VT7_HY_OPEN_UNITS'"):
        out.append('HY_OPEN_UNITS = %d' % int(flags.get('HY_OPEN_UNITS', '-1')))
    elif ln.startswith("HY_TOM_SHOPS = int(os.environ.get('VT7_HY_TOM_SHOPS'"):
        out.append('HY_TOM_SHOPS = %d; HY_TOM_MONEY = %d' % (int(flags.get('HY_TOM_SHOPS', '3')), int(flags.get('HY_TOM_MONEY', '12000'))))
    elif ln.startswith("HY_OFF = os.environ.get('VT7_HY_OFF'"):
        out.append("HY_OFF = '%s'" % flags.get('HY_OFF', ''))
    elif ln.startswith("HY_FRONTRUN = os.environ.get('VT7_HY_FRONTRUN'"):
        out.append('HY_FRONTRUN = %s' % ('True' if flags.get('HY_FRONTRUN', '0') == '1' else 'False'))
    elif ln.startswith("HYBRID_SRC = os.environ.get('VT7_HYBRID_SRC'"):
        out.append("HYBRID_SRC = ''")
    elif ln.startswith("_V43_SRC = ''"):
        if flags.get('HYBRID', '0') == '1':
            import zlib as _z, base64 as _b
            _src = open(flags['HYBRID_SRC'], encoding='utf-8').read()
            out.append("_V43_SRC = '%s'" % _b.b64encode(_z.compress(_src.encode('utf-8'), 9)).decode('ascii'))
        else:
            out.append(ln)
    elif ln.startswith("TB_ALL = os.environ.get('VT7_TB_ALL'"):
        out.append('TB_ALL = %s' % ('True' if flags.get('TB_ALL', '0') == '1' else 'False'))
    elif ln.startswith("TB_MIN_PF = int(os.environ.get('VT7_TB_MIN_PF'"):
        out.append('TB_MIN_PF = %d; TB_MIN_MONEY = %.1f' % (int(flags.get('TB_MIN_PF', '3')), float(flags.get('TB_MIN_MONEY', '12000'))))
    elif ln.startswith("DEAD_STOCK = os.environ.get('VT7_DEAD_STOCK'"):
        out.append('DEAD_STOCK = %s' % ('True' if flags.get('DEAD_STOCK', '0') == '1' else 'False'))
    elif ln.startswith("OPEN = os.environ.get('VT7_OPEN'"):
        out.append('OPEN = %r' % flags.get('OPEN', 'pump'))
    elif ln.startswith("CASH_GUARD = os.environ.get('VT7_CASH_GUARD'"):
        out.append('CASH_GUARD = %s' % ('True' if flags.get('CASH_GUARD', '0') == '1' else 'False'))
    elif ln.startswith("CASH_GUARD_MAX = float(os.environ.get('VT7_CASH_GUARD_MAX'"):
        out.append('CASH_GUARD_MAX = %.1f' % float(flags.get('CASH_GUARD_MAX', '600')))
    elif ln.startswith("CASH_GUARD_BUF = float(os.environ.get('VT7_CASH_GUARD_BUF'"):
        out.append('CASH_GUARD_BUF = %.1f' % float(flags.get('CASH_GUARD_BUF', '2')))
    elif ln.startswith("BOOK = os.environ.get('VT7_BOOK'"):
        out.append("BOOK = ''")
    elif ln.startswith("_BOOK_B64 = ''") and flags.get('BOOK'):
        _bk = json.dumps([json.load(open(p_)) for p_ in flags['BOOK'].split(',') if p_], separators=(',', ':')).encode('utf-8')
        out.append('_BOOK_B64 = %r   # 离线最优反应表(book_build.py, %d 字节, %s)' % (base64.b64encode(zlib.compress(_bk, 9)).decode('ascii'), len(_bk), flags['BOOK']))
    elif ln.startswith("PRIOR_TAB = os.environ.get('VT7_PRIOR_TAB'"):
        out.append("PRIOR_TAB = ''")
    elif ln.startswith("_PRIOR_B64 = ''") and flags.get('PRIOR_TAB'):
        _pr = json.dumps(json.load(open(flags['PRIOR_TAB'])), separators=(',', ':')).encode('utf-8')
        out.append('_PRIOR_B64 = %r   # 带级先验(tape_prior.py, %d 字节, %s)' % (base64.b64encode(zlib.compress(_pr, 9)).decode('ascii'), len(_pr), flags['PRIOR_TAB']))
    elif ln.startswith("J1C_PRIOR = os.environ.get('VT7_J1C_PRIOR'"):
        out.append('J1C_PRIOR = %s' % (flags.get('J1C_PRIOR', '0') == '1'))
    elif ln.startswith("J1C_PRIOR_TOPK = int(os.environ.get('VT7_J1C_PRIOR_TOPK'"):
        out.append('J1C_PRIOR_TOPK = %d' % int(flags.get('J1C_PRIOR_TOPK', '5')))
    elif ln.startswith("J1C_PRIOR_MIN_N = int(os.environ.get('VT7_J1C_PRIOR_MIN_N'"):
        out.append('J1C_PRIOR_MIN_N = %d' % int(flags.get('J1C_PRIOR_MIN_N', '10')))
    elif ln.startswith("J1C_BOOK = os.environ.get('VT7_J1C_BOOK'"):
        out.append('J1C_BOOK = %s' % (flags.get('J1C_BOOK', '0') == '1'))
    elif ln.startswith("J1C_D6MIN = int(os.environ.get('VT7_J1C_D6MIN'"):
        out.append('J1C_D6MIN = %d' % int(flags.get('J1C_D6MIN', '0')))
    elif ln.startswith("J1C_BOOK_MIN = float(os.environ.get('VT7_J1C_BOOK_MIN'"):
        out.append('J1C_BOOK_MIN = %s' % float(flags.get('J1C_BOOK_MIN', '0')))
    elif ln.startswith("EXEC_LIB = os.environ.get('VT7_EXEC_LIB'"):
        out.append("EXEC_LIB = ''")
    elif ln.startswith("_EXEC_META = ''") and flags.get('EXEC_LIB'):
        _ex = {'step': None, 'tapes': {}}
        for _p in flags['EXEC_LIB'].split(','):
            if not _p: continue
            _l1 = json.load(open(_p)); _ex['step'] = _l1['step']
            for _r, _vs in _l1['tapes'].items(): _ex['tapes'].setdefault(_r, []).extend(_vs)
        _meta = {'step': _ex['step'], 'seats': {r: [v['seat'] for v in vs] for r, vs in _ex['tapes'].items()}, 'lins': {r: [v.get('lin', '') for v in vs] for r, vs in _ex['tapes'].items()}}
        out.append('_EXEC_META = %r   # 本体执行带库元数据(build_exec_lib.py, %d 条带)' % (base64.b64encode(zlib.compress(json.dumps(_meta, separators=(',', ':')).encode('utf-8'), 9)).decode('ascii'), len(_ex['tapes'])))
    elif ln.startswith("_EXEC_TAPES = {}") and flags.get('EXEC_LIB'):
        _ex = {'tapes': {}}
        for _p in flags['EXEC_LIB'].split(','):
            if not _p: continue
            _l1 = json.load(open(_p))
            for _r, _vs in _l1['tapes'].items(): _ex['tapes'].setdefault(_r, []).extend(_vs)
        out.append('_EXEC_TAPES = %r' % {r: [base64.b64encode(zlib.compress(json.dumps(v['suffix'], separators=(',', ':')).encode('utf-8'), 9)).decode('ascii') for v in vs] for r, vs in _ex['tapes'].items()})
    elif ln.startswith("J1C_EXEC = int(os.environ.get('VT7_J1C_EXEC'"):
        out.append('J1C_EXEC = %d' % int(flags.get('J1C_EXEC', '0')))
    elif ln.startswith("VALMODEL = os.environ.get('VT7_VALMODEL'"):
        out.append("VALMODEL = ''")
    elif ln.startswith("_VALMODEL_B64 = ''") and flags.get('VALMODEL'):
        _vm = open(flags['VALMODEL'], 'rb').read()
        out.append('_VALMODEL_B64 = %r   # 决策点价值模型(export_valmodel.py, %d 字节)' % (base64.b64encode(zlib.compress(_vm, 9)).decode('ascii'), len(_vm)))
    elif ln.startswith("J1C_MODEL = os.environ.get('VT7_J1C_MODEL'"):
        out.append('J1C_MODEL = %s' % (flags.get('J1C_MODEL', '0') == '1'))
    elif ln.startswith("J1C_MODEL_STEPS = [int(x) for x in os.environ.get('VT7_J1C_MODEL_STEPS'"):
        out.append('J1C_MODEL_STEPS = %r' % [int(x) for x in flags.get('J1C_MODEL_STEPS', '216').split(',') if x])
    elif ln.startswith("VM_BODY_H16 = int(os.environ.get('VT7_VM_BODY_H16'"):
        out.append('VM_BODY_H16 = %d' % int(flags.get('VM_BODY_H16', '1')))
    elif ln.startswith("LIVE_OPP = os.environ.get('VT7_LIVE_OPP'"):
        out.append("LIVE_OPP = ''")
    elif ln.startswith("_LIVE_OPP_B64 = ''") and flags.get('LIVE_OPP'):
        _lo = open(flags['LIVE_OPP'], 'rb').read()
        out.append('_LIVE_OPP_B64 = %r   # 前沿活体对手带库(build_live_opp_lib.py, %d 字节)' % (base64.b64encode(zlib.compress(_lo, 9)).decode('ascii'), len(_lo)))
    elif ln.startswith("J1C_LIVE_STEPS = [int(x) for x in os.environ.get('VT7_J1C_LIVE_STEPS'"):
        out.append('J1C_LIVE_STEPS = %r' % [int(x) for x in flags.get('J1C_LIVE_STEPS', '').split(',') if x])
    elif ln.startswith("J1C_LIVEOPP = int(os.environ.get('VT7_J1C_LIVEOPP'"):
        out.append('J1C_LIVEOPP = %d' % int(flags.get('J1C_LIVEOPP', '0')))
    elif ln.startswith("CORPUS_LIB = os.environ.get('VT7_CORPUS_LIB'"):
        out.append("CORPUS_LIB = ''")
    elif ln.startswith("_CORPUS_INDEX = ''") and flags.get('CORPUS_LIB'):
        _cl = json.load(open(flags['CORPUS_LIB'])); _idx = {'from': _cl.get('from', 216), 'by_key': _cl['by_key'], 'meta': {k: {'keys': t.get('keys') or {}, 'bank': t.get('bank'), 'shops': t.get('shops'), 'fwr': t.get('fwr'), 'opp': t.get('opp', 0)} for k, t in _cl['tapes'].items()}}
        out.append('_CORPUS_INDEX = %r   # 语料状态键续带库索引 %d 条(来源见 source 字段)' % (base64.b64encode(zlib.compress(json.dumps(_idx, separators=(',', ':')).encode('utf-8'), 9)).decode('ascii'), len(_cl['tapes'])))
    elif ln.startswith("_CORPUS_TAPES = {}") and flags.get('CORPUS_LIB'):
        _cl = json.load(open(flags['CORPUS_LIB']))
        out.append('_CORPUS_TAPES = %r' % {k: base64.b64encode(zlib.compress(json.dumps(t['suffix'], separators=(',', ':')).encode('utf-8'), 9)).decode('ascii') for k, t in _cl['tapes'].items()})
    elif ln.startswith("J1C = os.environ.get('VT7_J1C'"):
        out.append('J1C = %s' % ('True' if flags.get('J1C', '0') == '1' else 'False'))
    elif ln.startswith("J1C_STEPS = [int(x) for x in os.environ.get('VT7_J1C_STEPS'"):
        out.append('J1C_STEPS = %r' % [int(x) for x in flags.get('J1C_STEPS', '216,288,360').split(',') if x])
    elif ln.startswith("J1 = os.environ.get('VT7_J1'"):
        out.append('J1 = %s' % ('True' if flags.get('J1', '0') == '1' else 'False'))
    elif ln.startswith("J1_K = int(os.environ.get('VT7_J1_K'"):
        out.append('J1_K = %d; J1_S = %d; J1_BUDGET = %.2f' % (int(flags.get('J1_K', '3')), int(flags.get('J1_S', '3')), float(flags.get('J1_BUDGET', '0.75'))))
    elif ln.startswith("J1C_S = int(os.environ.get('VT7_J1C_S'"):
        out.append('J1C_S = %d; J1C_BUDGET = %.2f' % (int(flags.get('J1C_S', flags.get('J1_S', '3'))), float(flags.get('J1C_BUDGET', flags.get('J1_BUDGET', '0.75')))))
    elif ln.startswith("SHED_GUARD = os.environ.get('VT7_SHED_GUARD'"):
        out.append('SHED_GUARD = %s' % ('True' if flags.get('SHED_GUARD', '0') == '1' else 'False'))
    elif ln.startswith("FORCE_ROUTE = int(os.environ['VT7_FORCE_ROUTE'])"):
        out.append('FORCE_ROUTE = None')
    elif ln.startswith("J1C_MARGIN = float(os.environ.get('VT7_J1C_MARGIN'"):
        out.append('J1C_MARGIN = %s' % float(flags.get('J1C_MARGIN', '0')))
    elif ln.startswith("J1C_OPPV43 = os.environ.get('VT7_J1C_OPPV43'"):
        out.append('J1C_OPPV43 = %s' % ('True' if flags.get('J1C_OPPV43', '0') == '1' else 'False'))
    elif ln.startswith("OPPID = os.environ.get('VT7_OPPID'"):
        out.append('OPPID = %s' % ('True' if flags.get('OPPID', '0') == '1' else 'False'))
    elif ln.startswith("OBJ_WIN = os.environ.get('VT7_OBJ'"):
        out.append('OBJ_WIN = %s' % ('True' if flags.get('OBJ', 'margin') == 'win' else 'False'))
    elif ln.startswith("OBJ_PHI = os.environ.get('VT7_OBJ'"):
        out.append('OBJ_PHI = %s' % ('True' if flags.get('OBJ', 'margin') == 'phi' else 'False'))
    elif ln.startswith("PHI_SIGMA_MIN = float(os.environ.get('VT7_PHI_SIGMA_MIN'"):
        out.append('PHI_SIGMA_MIN = %s' % float(flags.get('PHI_SIGMA_MIN', '1000')))
    elif ln.startswith("_OPP_SIG_PATH = os.environ.get('VT7_OPP_SIG'"):
        out.append("_OPP_SIG_PATH = ''")
    elif ln.startswith("_OPP_SIG = ''") and flags.get('OPPID', '0') == '1':
        _sg = json.load(open(flags.get('OPP_SIG', '/mnt/d/kaggle/data/index/opp_sig_0915.json')))
        _cp = {'routes': {r: {k: v[k] for k in ('216', '288', '360') if k in v} for r, v in _sg['routes'].items()}}
        out.append('_OPP_SIG = %r   # 对手净供给签名(0915): 64 路线在 216/288/360 步前的累计净卖出' % base64.b64encode(zlib.compress(json.dumps(_cp, separators=(',', ':')).encode('utf-8'), 9)).decode('ascii'))
    else:
        out.append(ln)
txt = '\n'.join(out)
bad = [l for l in txt.split('\n') if 'os.environ' in l and not l.strip().startswith('#')]
assert not bad, bad[:2]
import re as _re
_defs = _re.findall(r'^def (\w+)', txt, _re.M); assert _defs[-1] == 'agent', ('agent 必须是文件里最后一个 callable(Kaggle 取最后一个)', _defs)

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
    txt = '\n'.join(head) + txt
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
        txt = txt.replace('\ndef agent(obs, config=None):\n', '\n' + '\n'.join(probe) + '\ndef agent(obs, config=None):\n    _kg_probe(obs)\n', 1)
        assert '_kg_probe(obs)' in txt
    _defs = _re.findall(r'^def (\w+)', txt, _re.M); assert _defs[-1] == 'agent', _defs
open(out_path, 'w', encoding='utf-8').write(txt)
import hashlib
print('wrote %s %.1f KB md5 %s' % (out_path, len(txt.encode()) / 1024, hashlib.md5(txt.encode()).hexdigest()))
