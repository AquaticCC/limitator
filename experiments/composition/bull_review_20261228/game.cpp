// Independent audit. First solve the actual five-vertex token game. No use of
// the claimed formula, three loads, or threshold bounds in minimax or in chi.
// Only the comparison function after solving each state uses the manuscript.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>
using namespace std;
using Vec = array<int,5>;             // x, A, y, B', z
using Hist = array<int,12>;           // number of colors with each occupied set
int adj[5],mask_of[12],idx[32],delta[5][12];
int choose_[32][13];
void init(){
    for(auto [i,j]:vector<pair<int,int>>{{0,1},{1,2},{1,3},{2,3},{3,4}}){
        adj[i]|=1<<j;adj[j]|=1<<i;
    }
    int nr=0; fill_n(idx,32,-1);
    for(int bits=0;bits<32;bits++){
        bool ok=true;
        for(int i=0;i<5;i++) if((bits>>i&1)&&(adj[i]&bits))ok=false;
        if(ok){idx[bits]=nr;mask_of[nr++]=bits;}
    }
    assert(nr==12);
    for(int v=0;v<5;v++) for(int r=0;r<12;r++)
        delta[v][r]=(mask_of[r]>>v&1)?-1:idx[mask_of[r]|(1<<v)];
    for(int n=0;n<32;n++){
        choose_[n][0]=1;
        for(int k=1;k<=min(n,12);k++)choose_[n][k]=choose_[n-1][k-1]+choose_[n-1][k];
    }
}
// Stars and bars: a color can contain any independent subset of vertices.
int rank_h(const Hist& z){
    int total=0,key=0;
    for(int j=0;j<11;j++) {total+=z[j];key+=choose_[total+j][j+1];}
    return key;
}
struct Game{
    int w,P,factor[5],drop[12];vector<int8_t>chi;vector<uint8_t>memo;
    long long states=0,won=0,adversary=0,edges=0,miss=0,falsepos=0,falseneg=0;
    bool show=true;
    Game(int width,int colors):w(width),P(colors),memo(choose_[colors+11][11],0){
        int sz=1;
        for(int v=0;v<5;v++){factor[v]=sz;sz*=w+1;}
        chi.resize(sz,100);chi[0]=0;
        for(int r=0;r<12;r++){
            drop[r]=0;for(int v=0;v<5;v++)if(mask_of[r]>>v&1)drop[r]+=factor[v];
        }
        // Exact offline chromatic number for every multiplicity vector.
        // Delete one independent color class, minimizing over all choices.
        for(int n=1;n<sz;n++){
            int nz=0;for(int v=0;v<5;v++)if(n/factor[v]%(w+1))nz|=1<<v;
            for(int r=1;r<12;r++)if(!(mask_of[r]&~nz))
                chi[n]=min<int>(chi[n],1+chi[n-drop[r]]);
        }
    }
    bool solve(Hist& h,Vec& counts,int n){
        auto &r=memo[rank_h(h)];
        if(r)return r==2;
        bool win=true;states++;
        for(int v=0;v<5;v++){
            if(counts[v]==w||chi[n+factor[v]]>w) continue;
            adversary++;counts[v]++;
            bool possible=false;
            for(int k=0;k<12;k++)if(h[k]&&delta[v][k]>=0){
                int to=delta[v][k];assert(to>k);
                edges++;h[k]--;h[to]++;
                // Visit ALL legal choices, including those of losing strategies.
                bool child=solve(h,counts,n+factor[v]);
                possible=possible||child;
                h[to]--;h[k]++;
            }
            counts[v]--;win=win&&possible;
        }
        r=win?2:1;won+=win;
        // This observer cannot affect the oracle's answer or its search.
        compare(h,counts,win);
        return win;
    }
    void compare(const Hist& h,const Vec& n,bool win){
        int s=P-w,a=w-n[0]-n[1],b=w-n[3]-n[4],c=w-n[1]-n[2]-n[3];
        int i=0,j=0,t=h[0];
        for(int r=0;r<12;r++){
            if(delta[1][r]>=0)i+=h[r];
            if(delta[3][r]>=0)j+=h[r];
        }
        int H=min(a+b,c);
        int p=max(min(a,c),min(2*a,H)-2*s);
        int q=max(min(b,c),min(2*b,H)-2*s);
        int g=max({0,min({a,b,c})-s,min({2*a,2*b,max(a,b),c})-3*s});
        bool guess=i>=p&&j>=q&&i+j-t>=H&&t>=g;
        if(guess!=win){
            miss++; if(guess)falsepos++;else falseneg++;
            if(show){
                cerr<<"First difference W="<<w<<" s="<<s<<" guess="<<guess<<" truth="<<win<<" counts=";
                for(int x:n)cerr<<x<<",";
                cerr<<" histogram=";for(int x:h)cerr<<x<<",";cerr<<endl;show=false;
            }
        }
    }
};
int main(int argc,char** argv){
    init();
    int end=argc>1?atoi(argv[1]):14;assert(end>=1&&end<=15);
    cout<<"w,P,s,initial_win,states,won,legal_requests,reply_classes,inside_scope,false_positive,false_negative"<<endl;
    for(int w=1;w<=end;w++){
        bool first=true;
        // Increase palette one color at a time; test one extra when w<=8.
        for(int P=w;P<=19;P++){
            Game game(w,P);Hist h{};Vec v{};h[0]=P;
            bool win=game.solve(h,v,0);
            bool in=P>w&&w<=6*(P-w)+1;
            cout<<w<<","<<P<<","<<P-w<<","<<win<<","<<game.states<<","<<game.won<<","<<game.adversary
                <<","<<game.edges<<","<<in<<","<<game.falsepos<<","<<game.falseneg<<endl;
            assert(!game.falseneg);if(in)assert(!game.miss);
            if(win){
                if(first){assert(P==w+(w+4)/6);first=false;if(w<=8)continue;}
                break;
            }
        }
        assert(!first);
    }
}
