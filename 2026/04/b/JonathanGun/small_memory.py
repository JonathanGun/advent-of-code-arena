import os,sys
s=sys.stdin.buffer.read().replace(b'\n',b'')
n=1
while any(len({*s[i::n],63})>2 for i in range(n)):n+=1
print(n,flush=1)
os._exit(0)
