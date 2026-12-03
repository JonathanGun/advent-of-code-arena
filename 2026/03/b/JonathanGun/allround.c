//build:-std=gnu89 -static -nostdlib -O3 -N
asm("s:mov x8,x3;svc 0;ret");char R[4600],c,*p;long t;a,b,h;_start(n,i){for(;s(0,&c,1,63);)c&32?R[b*32+h/8]|=c%2<<h%8,h++:(n=h,h=0,b++);
#define L(o,s)(*(long*)(p+(o)*32+(s)/8)>>(s)%8)
for(a=1;a<n;a++)for(b=0;a+b<n;b++)for(h=0;h<n-a-b;h+=56)for(p=R+b*32;p<R+(n-a)*32;p+=32)t+=__builtin_popcountl(*(long*)(p+h/8)&L(a,b+h)&L(a-b,a+b+h)&L(-b,a+h)&-1UL>>8);for(i=20;R[--i]=t%10+48,t/=10;);s(1,R+i,20-i,64);s(0,0,0,93);}