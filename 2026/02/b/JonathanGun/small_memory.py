import os,sys
s,=sys.stdin
i=5
while'rvbgyo'[i]not in s:i-=1
print(6*len(s)-i,flush=1)
os._exit(0)
