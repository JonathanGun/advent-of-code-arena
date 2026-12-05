# Peak RSS is mostly the interpreter, and each new C path it runs (int('...'), %, bytes, sets, generators)
# faults in more of it, so this sticks to lists, //, str.replace and ord. One bytearray holds every value's
# state (0 unseen, 1 to do, 2 done) and find() picks the next to do, so there is no queue.
import os,sys
def N(t):
 n=0
 for c in t:n=n*10+ord(c)-48
 return n
A=[];M=[];D=[];R=[];o=k=0
for t in sys.stdin.buffer.read().decode().strip()[1:-1].split('] ['):
 if'-'in t:R+=t.split('->'),
 elif t=='oct':o=1
 elif t=='bksp':k=1
 elif t[0]=='*':M+=N(t[1:]),
 elif t[0]=='/':D+=N(t[1:]),
 else:A+=N(t),
if k:D+=10,
s=bytearray(10000);s[0]=1;i=0;n=0
while(i:=s.find(1,i))>=0:
 s[i]=2;n+=i;t=[]
 x=i
 for d in A:t+=x*10+d,
 for m in M:t+=x*m,
 for d in D:t+=x//d,
 for a,b in R:t+=N(str(x).replace(a,b)),
 if o:
  r=0;m=1
  while x:y=x//8;r+=(x-y*8)*m;x=y;m*=10
  t+=r,
 for u in t:
  if u<10000 and not s[u]:
   s[u]=1
   if u<i:i=u
print(n,flush=1)
os._exit(0)
