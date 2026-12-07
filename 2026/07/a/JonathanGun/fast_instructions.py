# Each line is found by one str.find over the input (in C), so only SHOVEL's lines are split. Positions
# are complex x+yj, parsed by complex() ("x,y" -> "x+yj"); halves are exact in floating point. The code
# is terse because CPython compiles it on every run. ponytail: no memo; SHOVEL's tree is under 40 lines.
import os,sys
t='\n'+sys.stdin.read()+'\n'
def p(n):
 i=t.find('\n'+n+' is ')+len(n)+5;w=t[i:t.find('\n',i)].split()
 if w[0]=='at':return complex(w[1].replace(',','+')+'j')
 if w[0]=='between':return(p(w[1])+p(w[3]))/2
 return p(w[2])+complex(w[0].replace(',','')+'j')
z=p('SHOVEL');os.write(1,b'%d,%d\n'%(z.real,z.imag));os._exit(0)
