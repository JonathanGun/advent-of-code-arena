#include<bits/stdc++.h>
int c[1000],n,p=1;int main(){while(std::cin>>n)c[n]++;for(int k=3;k--;){int b=0;for(n=1;n<1000;n++)if(c[n]&&(!c[b]||c[n]<c[b]))b=n;p*=b;c[b]=0;}std::cout<<p;}