d={}
for x in map(int,open(0)):d[x]=d.get(x,0)+1
*_,a,b,c=sorted(d,key=d.get)
print(a*b*c)