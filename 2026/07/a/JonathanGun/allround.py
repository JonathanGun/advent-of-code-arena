import os
t='\n'+open(0).read()+'\n'
def p(n):
 i=t.find('\n'+n+' is ')+len(n)+5;w=t[i:t.find('\n',i)].split()
 if w[0]=='at':return complex(w[1].replace(',','+')+'j')
 if w[0]=='between':return(p(w[1])+p(w[3]))/2
 return p(w[2])+complex(w[0].replace(',','')+'j')
z=p('SHOVEL');print('%d,%d'%(z.real,z.imag),flush=1);os._exit(0)
