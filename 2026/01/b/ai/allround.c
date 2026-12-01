#include<stdio.h>
int c[1000],n,p=1,k,i;int main(){for(;n=(k=getchar_unlocked())<48?!++c[n]:n*10+k-48,~k;);for(k=3,*c=9999;k--;p*=n,c[n]=0)for(i=n=0;++i<1e3;)c[i]&&c[i]<c[n]?n=i:0;printf("%d",p);}