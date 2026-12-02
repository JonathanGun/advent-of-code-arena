import os,sys
s,=sys.stdin
D={'r':0,'o':1,'y':2,'g':3,'b':4,'v':5}
def f(s):
 w=p=0
 for c in s:
  v=D[c]
  if v<=p:w+=1
  p=v
 return p+6*w
print(f(s),flush=1)
os._exit(0)
