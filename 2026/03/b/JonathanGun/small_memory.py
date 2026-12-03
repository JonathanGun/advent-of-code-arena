import os,sys
G=0
for l in sys.stdin:
 n=len(l);s=2*n;r=0
 for c in l:r=2*r+(c=='#')
 G=G<<s|r
c=0
for a in range(1,n):
 for b in range(n-a):P=G&G>>s*a+b;c+=(P&P>>abs(s*b-a)).bit_count()
print(c,flush=1)
os._exit(0)