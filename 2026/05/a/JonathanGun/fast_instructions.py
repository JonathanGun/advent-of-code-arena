# Three presses reach a few dozen values, so start-up and compiling this file are most of the count: the
# code stays short. Each button is one callable, a layer is one set comprehension, os._exit skips teardown.
import os
F=[]
for t in input()[1:-1].split('] ['):
 if'-'in t:a,b=t.split('->');F+=lambda x,a=a,b=b:int(str(x).replace(a,b)),
 elif'o'==t[0]:F+=lambda x:int('%o'%x),
 elif'b'==t[0]:F+=(10).__rfloordiv__,
 elif'*'==t[0]:F+=int(t[1:]).__mul__,
 elif'/'==t[0]:F+=int(t[1:]).__rfloordiv__,
 else:F+=lambda x,d=int(t):x*10+d,
s={0}
for _ in'abc':s={g(x)for x in s for g in F}
print(sum(s),flush=1)
os._exit(0)
