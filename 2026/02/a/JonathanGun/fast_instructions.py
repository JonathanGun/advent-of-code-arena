import os
s='r'+input()
print('roygbv'.find(s[-1])+6*(len(s)-1-sum(map(s.count,'ro ry rg rb rv oy og ob ov yg yb yv gb gv bv'.split()))),flush=1)
os._exit(0)
