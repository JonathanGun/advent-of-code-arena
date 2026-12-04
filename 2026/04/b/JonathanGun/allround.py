s=''.join(open(0).read().split())
print(next(n for n in range(1,9**9)if all(3>len({*s[i::n],'?'})for i in range(n))))