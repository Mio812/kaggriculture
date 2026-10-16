# -*- coding: utf-8 -*-
# 0921: 新版公开 kernel 的内嵌格式变了(thomas v13: _PAYLOAD b64+zlib;ahmed V52/V53: SOURCE_BLOB b85+zlib) —— 手工提取 main.py 并绑定入口
import json, re, base64, zlib, hashlib, ast, sys
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools'); import kernel_watch as KW
D = '/mnt/d/kaggle/data/kernels/0921/'; DEV = '/home/mio/kaggriculture/dev/'


def payload_b64(nb_file, cell, out, sha=None):
    n = json.load(open(D + nb_file, encoding='utf-8')); src = ''.join(n['cells'][cell]['source'])
    m = re.search(r"_PAYLOAD = '([^']+)'", src); blob = zlib.decompress(base64.b64decode(m.group(1)))
    print(out, 'bytes', len(blob), 'sha ok:', (hashlib.sha256(blob).hexdigest() == sha) if sha else 'n/a')
    open(DEV + out, 'w', encoding='utf-8', newline='\n').write(blob.decode('utf-8').replace('\r\n', '\n')); print(KW.bind_entry(DEV + out))


def blob_b85(nb_file, cell, out):
    n = json.load(open(D + nb_file, encoding='utf-8')); src = ''.join(n['cells'][cell]['source'])
    tree = ast.parse(src); blob = None; e = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == 'SOURCE_BLOB': blob = ast.literal_eval(node.value) if not isinstance(node.value, ast.Call) else ''.join(ast.literal_eval(e) for e in node.value.args[0].elts)
            if node.targets[0].id == 'EXPECTED_MAIN_SHA256': e = ast.literal_eval(node.value)
    data = zlib.decompress(base64.b85decode(blob)); print(out, 'bytes', len(data), 'sha ok:', hashlib.sha256(data).hexdigest() == e)
    open(DEV + out, 'w', encoding='utf-8', newline='\n').write(data.decode('utf-8').replace('\r\n', '\n')); print(KW.bind_entry(DEV + out))


if __name__ == '__main__':
    #payload_b64('the-metav4-farm-submission-v13.ipynb', 5, 'ext_thomas_v13.py', '9d63494603f88219857a3101d7dc19cc750ded04e5886732ee428580326967d9')
    blob_b85('kaggriculture-v53-opening-signature.ipynb', 2, 'ext_ahmed53.py')
    blob_b85('kaggriculture-v52-lean-flock-yarn-route.ipynb', 2, 'ext_ahmed52.py')
    n = json.load(open(D + 'kaggriculture-pipe16-idle-workers.ipynb', encoding='utf-8'))
    for i, c in enumerate(n['cells']):
        if c['cell_type'] == 'code':
            s = ''.join(c['source']); print('pipe16 cell', i, len(s), repr(s[:120]))
