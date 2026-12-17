#include <iostream>
#include <vector>
#include <set>
#include <algorithm>
#include <functional>
#include <time.h>

#define rep(i,n) for(int i=0;i<n;i++)
#define vec std::vector
#define vv vec<vec<int>>
#define PERM 511

const vec white(9,vec(9,-1));

struct sudoku{
    vv V;
    vec<int> xjudge,yjudge,bjudge;
    void erase(int x,int y){
        if(V[x][y]==-1)return;
        int a=x/3,b=y/3,v=V[x][y];
        xjudge[x]-=(1<<v);
        yjudge[y]-=(1<<v);
        bjudge[a*3+b]-=(1<<v);
        V[x][y]=-1;
    }
    void set(int x,int y,int v){
        if(V[x][y]>=0)erase(x,y);
        int a=x/3,b=y/3;
        V[x][y]=v;
        if(v==-1)return;
        xjudge[x]|=(1<<v);
        yjudge[y]|=(1<<v);
        bjudge[a*3+b]|=(1<<v);
    }
    sudoku(){
        V=white;
        xjudge=yjudge=bjudge=vec(9,0);
    }
    sudoku(vv input){
        V=white;
        xjudge=yjudge=bjudge=vec(9,0);
        rep(i,9)rep(j,9){
            if(input[i][j]<0)continue;
            set(i,j,input[i][j]);
        }
    }
    bool bsearch(int a,int b){
        // (a,b)ブロックの中で理詰め
        rep(v,9){
            int x=-1, y=-1;
            // i が入りうるのが1箇所だけだったらそこに入れる
            if(bjudge[a*3+b]&(1<<v))continue;
            rep(c,3)rep(d,3){
                int nx=a*3+c, ny=b*3+d;
                // (nx,ny)に入れるか？
                if(V[nx][ny]>=0)continue;
                if(xjudge[nx]&(1<<v))continue;
                if(yjudge[ny]&(1<<v))continue;
                
                // (nx,ny)は入れる
                if(x>=0){
                    x=-2,y=-2,c=3;
                    break;
                }
                else{
                    x=nx,y=ny;
                }
            }
            if(x>=0){
                set(x,y,v);
            }
            if(x==-1)return 0;
        }
        return 1;
    }

    bool xsearch(int x){
        // x行目の中で理詰め
        rep(v,9){
            int a=x/3, fy=-1, b;
            // v が入りうるのが1箇所だけだったらそこに入れる
            if(xjudge[x]&(1<<v))continue;
            rep(y,9){
                // (x,y)に入れるか？
                if(V[x][y]>=0)continue;
                if(yjudge[y]&(1<<v))continue;
                
                // ブロック番号
                b=y/3;
                if(bjudge[a*3+b]&(1<<v))continue;
                // 入れる
                if(fy>=0){
                    fy=-2,y=9;
                    break;
                }
                else{
                    fy=y;
                }
            }
            if(fy>=0){
                set(x,fy,v);
            }
            if(fy==-1)return 0;
        }
        return 1;
    }

    bool ysearch(int y){
        // y列目の中で理詰め
        rep(v,9){
            int b=y/3, fx=-1, a;
            // v が入りうるのが1箇所だけだったらそこに入れる
            if(yjudge[y]&(1<<v))continue;
            rep(x,9){
                // (x,y)に入れるか？
                if(V[x][y]>=0)continue;
                if(xjudge[x]&(1<<v))continue;
                
                // ブロック番号
                a=x/3;
                if(bjudge[a*3+b]&(1<<v))continue;
                // 入れる
                if(fx>=0){
                    fx=-2,x=9;
                    break;
                }
                else{
                    fx=x;
                }
            }
            if(fx>=0){
                set(fx,y,v);
            }
            if(fx==-1)return 0;
        }
        return 1;
    }
    bool csearch(int x,int y){
        // x,yに入れる数が1通りなら入れる
        if(V[x][y]>=0)return 1;
        int a=x/3,b=y/3,bl=a*3+b;
        int f=xjudge[x]|yjudge[y]|bjudge[bl];
        rep(v,9){
            if(f&(1<<v))continue;
            if(f+(1<<v)==PERM){
                set(x,y,v);
            }
            return 1;
        }
        return 0;
    }
    bool goodsearch(){
        rep(s,3)rep(t,3){
            if(!bsearch(s,t))return 0;
        }
        rep(s,9){
            if(!xsearch(s))return 0;
        }
        rep(s,3)rep(t,3){
            if(!bsearch(s,t))return 0;
        }
        rep(s,9){
            if(!ysearch(s))return 0;
        }
        rep(s,3)rep(t,3){
            if(!bsearch(s,t))return 0;
        }
        rep(s,3)rep(t,3){
            if(!csearch(s,t))return 0;
        }
        rep(s,3)rep(t,3){
            if(!bsearch(s,t))return 0;
        }
        return 1;
    }
    
    int validate(){
        bool ful=1;
        rep(i,9){
            int J=0;
            rep(j,9){
                if(J&(1<<V[i][j]))return -1;
                J|=(1<<V[i][j]);
            }
            if(J!=PERM)ful=0;
        }
        rep(j,9){
            int J=0;
            rep(i,9){
                if(J&(1<<V[i][j]))return -1;
                J|=(1<<V[i][j]);
            }
            if(J!=PERM)ful=0;
        }
        rep(a,3)rep(b,3){
            int J=0;
            rep(c,3)rep(d,3){
                int i=a*3+c;
                int j=b*3+d;
                if(J&(1<<V[i][j]))return -1;
                J|=(1<<V[i][j]);
            }
            if(J!=PERM)ful=0;
        }
        return ful;
    }
    void print(){
        rep(i,9)rep(j,9){
            if(V[i][j]<0)std::cout<<"?";
            else std::cout<<V[i][j]+1;
            if(j==8)std::cout<<"\n";
        }
    }
};

const vec perm = {5,3,4,0,2,1,7,6,8};

void shuffle_perm(vv& V){
    auto W=white;
    rep(i,9)rep(j,9){
        W[i][j]=V[perm[i]][perm[j]];
    }
    V=W;
}

void reverse_perm(vv& V){
    auto W=white;
    rep(i,9)rep(j,9){
        W[perm[i]][perm[j]]=V[i][j];
    }
    V=W;
}

vv integerinput(){
    vv V=white;
    rep(i,9)rep(j,9){
        // まだ入っていないところは0で受ける
        // デクリメントして-1と0~8にする
        std::cin>>V[i][j];
        V[i][j]--;
    }
    return V;
}

vv stringinput(){
    vv V=white;
    rep(i,9){
        std::string S;
        std::cin>>S;
        rep(j,9){
            if(S[j]=='?')S[j]='0';
            V[i][j]=S[j]-'0';
            V[i][j]--;
        }
    }
    return V;
}

// vv direct_string_input(){
//     vec<std::string> S = {
//         "000001000",
//         "260080100",
//         "007000800",
//         "008306050",
//         "002940000",
//         "000000060",
//         "306004002",
//         "800000706",
//         "000023090"
//         // "000000000",
//         // "000000000",
//         // "000000000",
//         // "000000000",
//         // "000000000",
//         // "000000000",
//         // "000000000",
//         // "000000000",
//         // "000000000",
//     };
//     vv V=white;
//     rep(i,9){
//         rep(j,9){
//             if(S[i][j]=='?')S[i][j]='0';
//             V[i][j]=S[i][j]-'0';
//             V[i][j]--;
//         }
//     }
//     return V;
// }

bool bruteforce(vec<bool>& cand,sudoku& S){
    int candc=0;
    rep(i,81){
        if(cand[i])candc++;
    }
    if(candc==0){
        if(S.validate()==1)return 1;
        else return 0;
    }
    candc=1;
    int ids=rand()%candc,id=0;
    candc=0;
    rep(i,81){
        if(cand[i]){
            if(candc==ids){
                id=i;
                break;
            }
            candc++;
        }
    }
    cand[id]=0;
    int x=id/9;
    int y=id%9;
    int a=x/3,b=y/3;
    if(S.V[x][y]>=0){
        return bruteforce(cand, S);
    }
    int ban=S.xjudge[x]|S.yjudge[y]|S.bjudge[a*3+b];
    rep(v,9){
        if(ban&(1<<v))continue;
        auto T=S;
        T.set(x,y,v);
        if(!T.goodsearch())continue;
        if(bruteforce(cand,T)){
            S=T;
            return 1;
        }
    }
    cand[id]=1;
    return 0;
}

void solve(vv& V,bool perm=1){
    if(perm)shuffle_perm(V);

    // 0 のところを順に埋める シンプルな理詰めを繰り返す
    sudoku S(V);
    
    rep(_,20){
        S.goodsearch();
    }
    vec<bool> cand(81,1);
    bruteforce(cand,S);
    V=S.V;
    if(perm)reverse_perm(V);
}

int main(){
    auto V=stringinput();
    solve(V,0);
    auto S=sudoku(V);
    S.print();
}