B=open(0).read().replace('/','//').replace('bksp','//10').split();S={0}
exec("S={int('%o'%x)if'c'in b else int(str(x).replace(*b[1:-1].split('->')))if'>'in b else eval('x'+'*10+'*(b[1]>'/')+b[1:-1])for x in S for b in B};"*3)
print(sum(S))