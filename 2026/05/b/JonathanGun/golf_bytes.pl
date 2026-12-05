@B=<>=~/[^] [
]+/g;@Q=0;for$x(@Q){push@Q,grep{$_<1e4&&!$T{$_}++&&($s+=$_)}map{/->/?eval"\$x=~s/$`/$'/gr":/\W/?int eval"$x$_":/\d/?$x*10+$_:/k/?int$x/10:sprintf"%o",$x}@B}print$s