s=open(0).read();n=s.find('\n');G=int(s.translate({35:49,46:48,10:'0'*n}),2)
print(sum(((H:=G&G<<t)&H<<2*n*t).bit_count()for t in range(1,n)))