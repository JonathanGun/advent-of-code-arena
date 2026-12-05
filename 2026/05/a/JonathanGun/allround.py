import os
e=''
for t in input()[1:-1].split('] ['):
 if'-'in t:e+="int(str(x).replace('%s','%s'))"%(*t.split('->'),)
 elif'o'==t[0]:e+="int('%o'%x)"
 elif'b'==t[0]:e+='x//10'
 elif t[0]in'*/':e+='x'+t.replace('/','//')
 else:e+='x*10+'+t
 e+=','
f=eval('lambda x:('+e+')')
s={0}
for _ in'abc':s={y for x in s for y in f(x)}
print(sum(s),flush=1);os._exit(0)
