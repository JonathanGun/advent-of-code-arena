B=open(0).read().replace('/','//').replace('bksp','//10').split();U={*range(10**4)};Q=[0]
for x in Q:N={int('%o'%x)if'c'in b else int(str(x).replace(*b[1:-1].split('->')))if'>'in b else eval('x'+'*10+'*(b[1]>'/')+b[1:-1])for b in B}&U;U-=N;Q+=N
print(sum(Q))