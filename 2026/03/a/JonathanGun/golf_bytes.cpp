#import<cstdio>
char g[1<<20];int n,c,i,t;int main(){while(~scanf("%s",g+n++*999));for(i=n*999;i--;)for(t=n;--t;)c+=g[i]&g[i+t]&g[i+t*999]&g[i+t*1000]&1;printf("%d",c);}