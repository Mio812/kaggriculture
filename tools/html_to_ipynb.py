# -*- coding: utf-8 -*-
# 0928 省 kernels pull 预算:把笔记本渲染页(__results__.html, 浏览器里 iframe 的 src)里的代码格还原成最小 .ipynb(只含代码格, 保留原缩进),
#   再交 tools/extract_nb_safe.py 做不执行的安全提取(有 sha 就校验)。不执行任何笔记本代码。
#   用法: python tools/html_to_ipynb.py <results.html> <输出目录(放在 kernels/ 下)>
import sys, os, re, json, html

src = open(sys.argv[1], encoding='utf-8', errors='replace').read()
out_dir = sys.argv[2]; os.makedirs(out_dir, exist_ok=True)
cells = []
for m in re.finditer(r'<div class="[^"]*highlight hl-ipython3[^"]*">\s*<pre>(.*?)</pre>', src, re.S):
    body = re.sub(r'<[^>]+>', '', m.group(1))                          # 只剥标签, 不动空白
    cells.append(html.unescape(body))
nb = {'cells': [{'cell_type': 'code', 'source': c.splitlines(True), 'metadata': {}, 'outputs': [], 'execution_count': None} for c in cells],
      'metadata': {'source': 'rendered __results__.html'}, 'nbformat': 4, 'nbformat_minor': 5}
json.dump(nb, open(os.path.join(out_dir, 'from_html.ipynb'), 'w', encoding='utf-8'), ensure_ascii=False)
print('代码格 %d 个, 总 %d 字符 → %s' % (len(cells), sum(len(c) for c in cells), out_dir))
for i, c in enumerate(cells):
    print('  [%d] %6d 字符 | %s' % (i, len(c), c.strip().splitlines()[0][:100] if c.strip() else ''))
