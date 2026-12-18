#define P(A)for(int i=27;i--+1;)putchar(((A)>>i)%2+48);puts("");
#define K(A)A;A;A;
main(){int B=61440,S=60,C=B+S,D=65532,X=getchar()-48;P(0)K(P(X%3-1?D:X-7?0:D))K(K(P(X%4?X>6?C:X>4?B:S:C)))K(P(X%7?X/2?D:S:S))K(K(P(X%2?S:(6&X)%6?X-2?S:B:C)))K(P(X%3-1?D:0))}