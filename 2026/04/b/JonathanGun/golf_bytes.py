s=open(0).read().replace('\n','');n=1
while any(len({*s[r::n],'?'})>2for r in range(n)):n+=1
print(n)
