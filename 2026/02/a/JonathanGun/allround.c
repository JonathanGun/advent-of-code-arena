//build:-std=gnu89 -static -nostdlib -O3 -N -funroll-loops
asm("s:mov x8,x3;svc 0;ret");char b[4097];short u;_start(n,i){for(n=s(0,b+1,b,63);i++<n;)u+=(char)(b[i]*52^36)<=(char)(b[i-1]*52^36);u=6*u+(5375001360>>b[n]%12*3&7);for(i=9;b[--i]=u%10+48,u/=10;);s(1,b+i,9-i,64);s(0,0,0,93);}
