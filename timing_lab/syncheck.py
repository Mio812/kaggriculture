import ast, sys, difflib
p = sys.argv[1] if len(sys.argv) > 1 else '/home/mio/kaggriculture/dev/vN26a.py'
ast.parse(open(p, encoding='utf-8').read())
print('syntax OK', p)
a = open('/home/mio/kaggriculture/dev/vN22a.py', encoding='utf-8').read().splitlines()
b = open(p, encoding='utf-8').read().splitlines()
d = list(difflib.unified_diff(a, b, 'vN22a', 'vN26a', lineterm='', n=1))
print('\n'.join(d))
print('--- diff lines: %d ---' % len(d))
