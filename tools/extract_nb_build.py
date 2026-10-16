# -*- coding: utf-8 -*-
# 0925:对 kernel_watch 认不出内嵌格式的笔记本, 在隔离临时目录里执行「构建单元」(最大的代码单元)及其前置小单元(跳过画图/分析单元),
#   取出生成的 main.py(或 submission.tar.gz 里的 main.py), 入口绑定到最后一个 callable(Kaggle 规则, 见记忆 entry-point-last-callable-0918)。
#   ⛔ 只解码写文件, 不提交;每个笔记本单独子进程、超时 180 s。
#   用法: python tools/extract_nb_build.py <笔记本目录名> ...   (目录在 /mnt/d/kaggle/data/kernels/ 下)
import os, sys, json, glob, subprocess, tarfile, shutil, ast
KDIR = '/mnt/d/kaggle/data/kernels'; DEV = '/home/mio/kaggriculture/dev'; PY = sys.executable
SKIP = ('import pandas', 'matplotlib', 'from IPython', 'plt.', 'display(', 'SHOW_ANALYSIS', 'kaggle_environments', 'make(')


def last_callable(src):
    names = []
    for node in ast.parse(src).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)): names.append(node.name)
        elif isinstance(node, ast.Assign) and isinstance(node.value, (ast.Lambda, ast.Name)):
            names += [t.id for t in node.targets if isinstance(t, ast.Name)]
    return names[-1] if names else None


for slug in sys.argv[1:]:
    d = os.path.join(KDIR, slug); nbs = glob.glob(d + '/*.ipynb')
    if not nbs: print('  ⚠️ %s 无笔记本' % slug); continue
    cells = [''.join(c['source']) for c in json.load(open(nbs[0]))['cells'] if c['cell_type'] == 'code']
    k = max(range(len(cells)), key=lambda i: len(cells[i]))
    use = [c for c in cells[:k] if len(c) < 20000 and not any(s in c for s in SKIP)] + [cells[k]]
    if k + 1 < len(cells) and ('tarfile' in cells[k + 1] or 'main.py' in cells[k + 1]):
        nxt = cells[k + 1].split('\n'); cut = next((i for i, l in enumerate(nxt) if any(s in l for s in SKIP)), len(nxt))
        use.append('\n'.join(nxt[:cut]))                               # 打包单元里常在写完 tar 后接 kaggle_environments 自测 ⇒ 截到第一处分析/自测行为止
    bd = os.path.join(d, 'build'); shutil.rmtree(bd, ignore_errors=True); os.makedirs(bd)
    code = '\n\n'.join(('\n'.join(l for l in c.split('\n') if not l.lstrip().startswith(('%', '!')))) for c in use)
    code = code.replace('/kaggle/working', bd).replace('/kaggle/tmp', bd)          # 笔记本写 /kaggle/working ⇒ 改写到隔离目录
    open(os.path.join(bd, '_build.py'), 'w').write(code)
    p = subprocess.run([PY, '_build.py'], cwd=bd, capture_output=True, text=True, timeout=180)
    cand = [f for f in glob.glob(bd + '/**/main.py', recursive=True)]
    if not cand:
        for tz in glob.glob(bd + '/**/*.tar.gz', recursive=True):
            with tarfile.open(tz) as t:
                m = [x for x in t.getmembers() if x.name.endswith('main.py')]
                if m: t.extract(m[0], bd); cand = glob.glob(bd + '/**/main.py', recursive=True); break
    if not cand: print('  ⚠️ %s 构建后没找到 main.py(rc %d): %s' % (slug, p.returncode, (p.stderr or p.stdout).strip()[-200:])); continue
    src = open(cand[0]).read(); lc = last_callable(src)
    out = os.path.join(DEV, 'ext_%s.py' % slug.replace('-', '_')[:60])
    bind = '\n\nagent = [_v for _v in list(globals().values()) if callable(_v)][-1]   # 0925 入口绑定: 与 Kaggle 同一规则(运行时 globals 里最后一个 callable), 不用静态解析\n'
    open(out, 'w').write(src + bind)
    print('  ✅ %s → %s(%d 行, 最后 callable = %s)' % (slug, os.path.basename(out), src.count('\n'), lc))
