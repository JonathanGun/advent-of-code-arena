#import<iostream>
char s[1<<16];int n,i,j,b=1;int main(){for(char c;std::cin>>c;)s[i++]=c;for(;b;)for(b=0,i=!++n;!b*s[i];i++)for(j=i;s[j+=n];)b|=s[i]-s[j]&&s[i]&s[j]&64;std::cout<<n;}