G=0
for l in open(0):n=len(l);G=G<<2*n|int(l.translate({35:49,46:48}),2)
print(sum(((P:=G&G>>2*n*a)&P>>a).bit_count()for a in range(1,n)))