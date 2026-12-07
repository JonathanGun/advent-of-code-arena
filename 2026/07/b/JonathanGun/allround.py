import os
t='\n'+open(0).read()+'\n';D={};W=set()
def S(e):
 o={}
 for k,c in e.items():
  for k,d in(S(D[k])if k in D else{k:1}).items():o[k]=o.get(k,0)+c*d
 return o
def p(n):
 if n in D:return S(D[n])
 if n in W:return{n:1}
 W.add(n);i=t.find('\n'+n+' is ')+len(n)+5;w=t[i:t.find('\n',i)].split()
 if w[0]=='at':e={'':complex(w[1].replace(',','+')+'j')}
 else:
  b=w[0]=='between';e={'':0 if b else complex(w[0].replace(',','')+'j')}
  for m in w[1::2]if b else w[2:]:
   for k,d in p(m).items():e[k]=e.get(k,0)+d/(1+b)
 W.remove(n);a=e.pop(n,0);D[n]=e={k:c/(1-a)for k,c in e.items()};return e
z=p('X')[''];print('%d,%d'%(round(z.real),round(z.imag)),flush=1);os._exit(0)
