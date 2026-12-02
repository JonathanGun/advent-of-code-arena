#import<iostream>
int t;int main(){for(char c;std::cin>>c;)t+=6-(t+1279%c/2)%6;std::cout<<t;}