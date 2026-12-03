I=open(0).read();n=I.find('\n');G=int(I.translate({35:49,46:48,10:'0'*n}),2);r=range(n)
print(sum(((H:=G&G<<s*2*n+t)&H<<t*2*n-s).bit_count()for s in r for t in r[1:]))