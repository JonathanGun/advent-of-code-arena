@B=<>=~/[^] [
]+/g;@S=0;@S=map{$x=$_;map{/->/?eval"\$x=~s/$`/$'/gr":/\W/?int eval"$x$_":/\d/?$x*10+$_:/k/?int$x/10:sprintf"%o",$x}@B}@S for 1..3;$s+=$_*!$T{$_}++for@S;print$s