with t as(select distinct value/instr(s,'
')*999+value%instr(s,'
')k from(select readfile('/dev/fd/0')s),generate_series(1,length(s))where substr(s,value,1)=x'23')select count(*)from t p,t q,t r,t s where q.k>p.k+998 and r.k=p.k+(q.k-p.k)/999-(q.k-p.k)%999*999 and s.k=r.k+q.k-p.k