read l;S=0
for k in 1 2 3;do T=();for x in $S;do for b in ${l//[][]/};do case $b in *-*)y=${x//${b%-*}/${b#*>}};;o*)printf -v y %o $x;;b*)y=$[x/10];;?)y=$[x*10+b];;*)y=$[x$b];;esac;T[y]=1;done;done;S=${!T[@]};done
echo $[${S// /+}]