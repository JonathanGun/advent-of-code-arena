read l;Q=0
while x=${Q[i++]};[ $x ];do for b in ${l//[][]/};do case $b in *-*)y=${x//${b%-*}/${b#*>}};;o*)printf -v y %o $x;;b*)y=$[x/10];;?)y=$[x*10+b];;*)y=$[x$b];;esac;((y<10000&&!V[y]++))&&Q+=($y);done;done
echo $[${Q[@]/%/+}0]