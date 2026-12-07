class D(dict):__missing__=id
s=open(0).read()+"\n"
for a,b in zip('is at from between and ,'.split(),'= 0+ + .5* +.5* j+'.split()):s=s.replace(a,b)
exec(s*99,{},d:=D());v=d['SHOVEL']
print('%.0f,%.0f'%(v.imag,v.real))