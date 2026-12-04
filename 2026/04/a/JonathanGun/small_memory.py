import os,sys
t=0
for s in sys.stdin.buffer:
 s=s.strip();n=1
 while any(len({*s[i::n],63})>2 for i in range(n)):n+=1
 if s:t+=n
print(t,flush=1)
os._exit(0)
