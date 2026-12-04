#import<cstdio>
char s[1<<20],*p=s;int t,n,i,j,b;int main(){for(;~scanf("%s",p);p+=20,t+=n)for(n=0;!n|b;)for(b=0,i=!++n;p[i];i++)for(j=i;p[j+=n];)b|=p[i]-p[j]&&p[i]&p[j]&64;printf("%d",t);}