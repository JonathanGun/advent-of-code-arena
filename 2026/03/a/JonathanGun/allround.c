//build:-std=gnu89 -static -nostdlib -O3 -N
asm("s:mov x8,x3;svc 0;ret");char R[4600],o[150],*p;long t;a,b,h;_start(n,i){for(;s(0,o+n,1,63),o[n]&32;n++);for(;b<n;b++,s(0,o,n+1,63))for(h=0;h<n;h++)R[b*32+h/8]|=o[h]%2<<h%8;
#define L(o,s)(*(long*)(p+(o)*32+(s)/8)>>(s)%8)
for(a=1;a<n;a++)for(h=0;h<n-a;h+=56)for(p=R;p<R+(n-a)*32;p+=32)t+=__builtin_popcountl(L(0,h)&L(a,h)&L(a,a+h)&L(0,a+h)&-1UL>>8);for(i=20;R[--i]=t%10+48,t/=10;);s(1,R+i,20-i,64);s(0,0,0,93);}