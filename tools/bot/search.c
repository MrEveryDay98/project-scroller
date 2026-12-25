// A 6502 with the game's memory: runs one update (the vblank routine) at a time, and searches for buttons that reach a goal.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
typedef struct { u8 ram[2048], sram[8192]; u8 bank, shift, bits, poll; } St;
static u8 prg[0x20000];
typedef struct { St *s; u8 a,x,y,sp,p,pad,pads; u16 pc; } Cpu;
void setprg(const u8*d){memcpy(prg,d,0x20000);}
static inline u8 rd(Cpu*c,u16 a){St*s=c->s;
 if(a<0x2000)return s->ram[a&2047]; if(a>=0xC000)return prg[0x1C000+a-0xC000]; if(a>=0x8000)return prg[s->bank*0x4000+a-0x8000];
 if(a>=0x6000)return s->sram[a-0x6000]; if((a&0xE007)==0x2002){s->poll^=0x40;return 0x80|s->poll;}
 if(a==0x4016){u8 v=c->pads>>7;c->pads=c->pads<<1|1;return 0x40|v;} return a==0x4017?0x40:0;}
static inline void wr(Cpu*c,u16 a,u8 v){St*s=c->s;
 if(a<0x2000)s->ram[a&2047]=v; else if(a>=0x6000&&a<0x8000)s->sram[a-0x6000]=v; else if(a==0x4016){if(v&1)c->pads=c->pad;}
 else if(a>=0x8000){if(v&0x80){s->shift=s->bits=0;return;} s->shift|=(v&1)<<s->bits++; if(s->bits==5){if(a>=0xE000)s->bank=s->shift&7;s->shift=s->bits=0;}}}
#define N 128
#define V 64
#define D_ 8
#define I_ 4
#define Z 2
#define C_ 1
#define NZ(v) (c->p=(c->p&~(N|Z))|((v)&N)|((u8)(v)?0:Z))
#define PUSH(v) (c->s->ram[0x100|c->sp--]=(v))
#define POP() (c->s->ram[0x100|(u8)++c->sp])
static void adc(Cpu*c,u8 m){unsigned r=c->a+m+(c->p&1);c->p=(c->p&~(V|C_))|((~(c->a^m)&(c->a^r)&0x80)?V:0)|(r>255);c->a=r;NZ(c->a);}
static void cmp(Cpu*c,u8 r,u8 m){u8 v=r-m;c->p=(c->p&~C_)|(r>=m);NZ(v);}
static int step(Cpu*c){u8 op=rd(c,c->pc++);u16 a=0,t;u8 m;
#define IMM a=c->pc++
#define ZP a=rd(c,c->pc++)
#define ZPX a=(u8)(rd(c,c->pc++)+c->x)
#define ZPY a=(u8)(rd(c,c->pc++)+c->y)
#define AB a=rd(c,c->pc)|rd(c,c->pc+1)<<8,c->pc+=2
#define ABX AB,a+=c->x
#define ABY AB,a+=c->y
#define INX_ t=(u8)(rd(c,c->pc++)+c->x),a=rd(c,t)|rd(c,(u8)(t+1))<<8
#define INY_ t=rd(c,c->pc++),a=(rd(c,t)|rd(c,(u8)(t+1))<<8)+c->y
#define ALU(o,e) case o|9:IMM;e;break;case o|5:ZP;e;break;case o|0x15:ZPX;e;break;case o|0xD:AB;e;break;case o|0x1D:ABX;e;break;case o|0x19:ABY;e;break;case o|1:INX_;e;break;case o|0x11:INY_;e;break;
#define RMW(o,e) case o|6:ZP;m=rd(c,a);e;wr(c,a,m);NZ(m);break;case o|0x16:ZPX;m=rd(c,a);e;wr(c,a,m);NZ(m);break;case o|0xE:AB;m=rd(c,a);e;wr(c,a,m);NZ(m);break;case o|0x1E:ABX;m=rd(c,a);e;wr(c,a,m);NZ(m);break;
#define SHA(o,e) case o:m=c->a;e;c->a=m;NZ(m);break;
#define ASL_ (c->p=(c->p&~C_)|m>>7,m<<=1)
#define LSR_ (c->p=(c->p&~C_)|(m&1),m>>=1)
#define ROL_ (t=c->p&1,c->p=(c->p&~C_)|m>>7,m=m<<1|t)
#define ROR_ (t=c->p&1,c->p=(c->p&~C_)|(m&1),m=m>>1|t<<7)
#define BR(o,cond) case o:m=rd(c,c->pc++);if(cond)c->pc+=(int8_t)m;break;
 switch(op){
 ALU(0x00,(c->a|=rd(c,a),NZ(c->a))) ALU(0x20,(c->a&=rd(c,a),NZ(c->a))) ALU(0x40,(c->a^=rd(c,a),NZ(c->a))) ALU(0x60,adc(c,rd(c,a))) ALU(0xA0,(c->a=rd(c,a),NZ(c->a))) ALU(0xC0,cmp(c,c->a,rd(c,a))) ALU(0xE0,adc(c,~rd(c,a)))
 case 0x85:ZP;wr(c,a,c->a);break;case 0x95:ZPX;wr(c,a,c->a);break;case 0x8D:AB;wr(c,a,c->a);break;case 0x9D:ABX;wr(c,a,c->a);break;case 0x99:ABY;wr(c,a,c->a);break;case 0x81:INX_;wr(c,a,c->a);break;case 0x91:INY_;wr(c,a,c->a);break;
 RMW(0x00,ASL_) RMW(0x20,ROL_) RMW(0x40,LSR_) RMW(0x60,ROR_) RMW(0xC0,m--) RMW(0xE0,m++) SHA(0x0A,ASL_) SHA(0x2A,ROL_) SHA(0x4A,LSR_) SHA(0x6A,ROR_)
 case 0xA2:IMM;c->x=rd(c,a);NZ(c->x);break;case 0xA6:ZP;c->x=rd(c,a);NZ(c->x);break;case 0xB6:ZPY;c->x=rd(c,a);NZ(c->x);break;case 0xAE:AB;c->x=rd(c,a);NZ(c->x);break;case 0xBE:ABY;c->x=rd(c,a);NZ(c->x);break;
 case 0xA0:IMM;c->y=rd(c,a);NZ(c->y);break;case 0xA4:ZP;c->y=rd(c,a);NZ(c->y);break;case 0xB4:ZPX;c->y=rd(c,a);NZ(c->y);break;case 0xAC:AB;c->y=rd(c,a);NZ(c->y);break;case 0xBC:ABX;c->y=rd(c,a);NZ(c->y);break;
 case 0x86:ZP;wr(c,a,c->x);break;case 0x96:ZPY;wr(c,a,c->x);break;case 0x8E:AB;wr(c,a,c->x);break;case 0x84:ZP;wr(c,a,c->y);break;case 0x94:ZPX;wr(c,a,c->y);break;case 0x8C:AB;wr(c,a,c->y);break;
 case 0xE0:IMM;cmp(c,c->x,rd(c,a));break;case 0xE4:ZP;cmp(c,c->x,rd(c,a));break;case 0xEC:AB;cmp(c,c->x,rd(c,a));break;case 0xC0:IMM;cmp(c,c->y,rd(c,a));break;case 0xC4:ZP;cmp(c,c->y,rd(c,a));break;case 0xCC:AB;cmp(c,c->y,rd(c,a));break;
 case 0x24:ZP;goto bit;case 0x2C:AB;bit:m=rd(c,a);c->p=(c->p&~(N|V|Z))|(m&(N|V))|(m&c->a?0:Z);break;
 case 0xAA:c->x=c->a;NZ(c->x);break;case 0x8A:c->a=c->x;NZ(c->a);break;case 0xA8:c->y=c->a;NZ(c->y);break;case 0x98:c->a=c->y;NZ(c->a);break;case 0xBA:c->x=c->sp;NZ(c->x);break;case 0x9A:c->sp=c->x;break;
 case 0xCA:c->x--;NZ(c->x);break;case 0xE8:c->x++;NZ(c->x);break;case 0x88:c->y--;NZ(c->y);break;case 0xC8:c->y++;NZ(c->y);break;
 case 0x18:c->p&=~C_;break;case 0x38:c->p|=C_;break;case 0x58:c->p&=~I_;break;case 0x78:c->p|=I_;break;case 0xD8:c->p&=~D_;break;case 0xF8:c->p|=D_;break;case 0xB8:c->p&=~V;break;case 0xEA:break;
 case 0x48:PUSH(c->a);break;case 0x68:c->a=POP();NZ(c->a);break;case 0x08:PUSH(c->p|0x30);break;case 0x28:c->p=POP();break;
 BR(0x10,!(c->p&N)) BR(0x30,c->p&N) BR(0x50,!(c->p&V)) BR(0x70,c->p&V) BR(0x90,!(c->p&C_)) BR(0xB0,c->p&C_) BR(0xD0,!(c->p&Z)) BR(0xF0,c->p&Z)
 case 0x4C:AB;c->pc=a;break;case 0x6C:AB;c->pc=rd(c,a)|rd(c,(a&0xFF00)|(u8)(a+1))<<8;break;
 case 0x20:AB;t=c->pc-1;PUSH(t>>8);PUSH(t&255);c->pc=a;break;case 0x60:t=POP();t|=POP()<<8;c->pc=t+1;break;case 0x40:c->p=POP();t=POP();t|=POP()<<8;c->pc=t;break;
 default:return 0;}
 return 1;}
// 1: done, 0: the game has begun to load something, or stopped
int update(St*s,int pad){Cpu c;memset(&c,0,sizeof c);c.s=s;c.pad=pad;c.p=0x34;c.sp=0xFF;
 PUSH_:; c.s->ram[0x1FF]=0xC0;c.s->ram[0x1FE]=0x10;c.s->ram[0x1FD]=c.p;c.sp=0xFC;c.p|=I_;c.pc=prg[0x1FFFA]|prg[0x1FFFB]<<8;
 for(int n=0;n<45000;n++){ if(!step(&c))return 0; if(c.sp==0xFF&&c.pc>=0xC010&&c.pc<0xC01B)return 1;} return 0;}
#include <pthread.h>
#include <time.h>
typedef struct { u16 addr; u8 op, val; } Cond;           // op 0 ==, 1 !=, 2 >=, 3 any bit of val, 4 <
typedef struct { Cond c[8]; int n; int term;             // term 1: judged when the place is left, 0: at every update
  int tx, ty;                                            // where to go: page*256+x, y; -1 none
  u16 watch[6]; int nw;                                  // more bytes that make a spot a different one
  Cond bad[8]; int nb;                                   // never: the try ends
  int boss;                                              // place of the boss among the monsters, -1 none
  int cast;                                              // SELECT among the moves
  double secs; int maxnodes; int seeds; } Goal;
typedef struct { u8 ram[2048], lo[1024]; u8 *hi; u8 bank,shift,bits,poll; int parent, depth, visits, prog; u8 pad[96], len[96]; int nr; u64 key; } Node;
typedef struct { const St*s0; const Goal*g; u32 seed; volatile int *stop; volatile int *best_dep; volatile double *found; u8*out; int cap; int res; int nodes; long ups; int best; int mine; St last; } Job;
static inline u32 rnd(u32*s){*s^=*s<<13;*s^=*s>>17;*s^=*s<<5;return *s;}
static int cond(const u8*r,const Cond*c){u8 v=r[c->addr&2047];switch(c->op){case 0:return v==c->val;case 1:return v!=c->val;case 2:return v>=c->val;case 3:return (v&c->val)!=0;case 5:return (int8_t)v<(int8_t)c->val;case 6:return (int8_t)v>=(int8_t)c->val;default:return v<c->val;}}
static int all(const u8*r,const Goal*g){for(int i=0;i<g->n;i++)if(!cond(r,g->c+i))return 0;return 1;}
static int anybad(const u8*r,const Goal*g){for(int i=0;i<g->nb;i++)if(cond(r,g->bad+i))return 1;return 0;}
void assist(St*s){s->ram[0x774]=0xFF;s->ram[0x773]=0xFF;}
static u64 key(const St*s,const St*s0,const Goal*g){const u8*r=s->ram;u64 k;
 if(r[0x736]==5)k=r[0x73]<<8|r[0x74];
 else{int hp=0;if(r[0x728])for(int i=0;i<6;i++)if(r[0xB6+i]==1&&r[0xA1+i]>=0x1C)hp+=1+(r[0xC2+i]>>3);
  int ch=0;for(int i=0;i<0x340;i++)ch+=s->sram[i]!=s0->sram[i];ch=(ch+3)/4;if(ch>15)ch=15;
  k=(u64)(r[0x3B]<<5|r[0x4D]>>3)<<8|(r[0x29]>>3)|(u64)(r[0x479]?1:0)<<24|(u64)(r[0x793]&15)<<25|(u64)r[0x728]<<30|(u64)(r[0x74C]&15)<<32|(u64)(hp&63)<<36|(u64)ch<<42;}
 if(r[0x524]||r[0x74C])k^=((u64)r[0x524]<<8|r[0x566]>>2)*0x9E3779B97F4A7C15ull>>20;
 u64 h=1469598103934665603ull;if(g->boss>=0)h=(h^r[0xC2+g->boss]^(u64)(r[0x3C+g->boss]<<5|r[0x4E +g->boss]>>3)<<8)*1099511628211ull;for(int i=0;i<g->nw;i++)h=(h^r[g->watch[i]&2047])*1099511628211ull;return k^(h<<47)^(h>>5&0xFFull<<47);}
static int progress(const u8*r,const Goal*g){if(g->boss>=0){int k=g->boss;int x=(int8_t)r[0x3B]*256+r[0x4D],bx=(int8_t)r[0x3C+k]*256+r[0x4E +k];return -r[0xC2+k]*24-abs(x-bx)/4;}if(g->tx==-1)return 0;int x,y;if(r[0x736]==5){return -(abs(r[0x74]-g->tx)+abs(r[0x73]-g->ty))*16;}x=(int)(int8_t)r[0x3B]*256+r[0x4D];y=r[0x29];return -(abs(x-g->tx)+(g->ty<0?0:abs(y-g->ty)/2));}
static const u8 SIDE[][3]={{1,8,24},{2,8,24},{0x81,10,24},{0x82,10,24},{0x41,4,6},{0x42,4,6},{0x80,8,24},{4,6,24},{8,6,30},{0x44,4,6},{0x40,4,6},{0x84,10,24},{0xC1,6,10},{0xC2,6,10},{0,4,16},{5,8,20},{6,8,20},{0x85,10,24},{0x86,10,24}};
static void*work(void*q){Job*j=q;const Goal*g=j->g;u32 R=j->seed*2654435761u|1;Node*a=malloc(sizeof(Node)*(size_t)g->maxnodes);int n=1;int H=1<<18;int*tab=malloc(H*4);memset(tab,-1,H*4);
 St s=*j->s0;const St*s0=j->s0;struct timespec t0,t1;clock_gettime(CLOCK_MONOTONIC,&t0);j->res=-1;j->best=-1<<30;
 memcpy(a[0].ram,s.ram,2048);memcpy(a[0].lo,s.sram,1024);a[0].hi=0;a[0].bank=s.bank;a[0].shift=s.shift;a[0].bits=s.bits;a[0].poll=s.poll;a[0].parent=-1;a[0].depth=0;a[0].visits=0;a[0].nr=0;a[0].prog=progress(s.ram,g);a[0].key=key(&s,s0,g);tab[a[0].key%H]=0;
 int mode0=s.ram[0x736],room0=s.ram[0x561];
 while(!*j->stop){clock_gettime(CLOCK_MONOTONIC,&t1);if(t1.tv_sec-t0.tv_sec+(t1.tv_nsec-t0.tv_nsec)*1e-9>g->secs)break;
  if(*j->found>0){double e=t1.tv_sec-t0.tv_sec+(t1.tv_nsec-t0.tv_nsec)*1e-9;if(e>*j->found*1.6+0.4)break;}
  int b=rnd(&R)%n;int m=rnd(&R)%100;
  if(m<45){for(int i=0;i<5;i++){int k=rnd(&R)%n;if(a[k].visits<a[b].visits)b=k;}}
  else if(m<70&&(g->tx!=-1||g->boss>=0)){for(int i=0;i<24;i++){int k=rnd(&R)%n;if(a[k].depth-a[k].prog*2/3+a[k].visits*8<a[b].depth-a[b].prog*2/3+a[b].visits*8)b=k;}}
  else if(m<90&&(g->tx!=-1||g->boss>=0)){for(int i=0;i<(m<60?20:6);i++){int k=rnd(&R)%n;if(a[k].prog-a[k].visits*6>a[b].prog-a[b].visits*6)b=k;}}
  a[b].visits++;Node*p=a+b;if(p->depth>=*j->best_dep){a[b].visits+=50;continue;}memcpy(s.ram,p->ram,2048);memcpy(s.sram,p->lo,1024);memcpy(s.sram+1024,p->hi?p->hi:s0->sram+1024,7168);s.bank=p->bank;s.shift=p->shift;s.bits=p->bits;s.poll=p->poll;
  u8 pad[96],len[96];int nr=0,dep=p->depth;int cur=b;
  while(nr<22){int k,l;
   if(s.ram[0x736]==5){k=1<<(rnd(&R)%4);l=16;}
   else if(s.ram[0x74C]==1){k=rnd(&R)%3?0x10:0x80;if(nr&&pad[nr-1])k=0;l=k?4:20;}
   else if(s.ram[0x74C]>=2){k=0xFF;l=1000;}
   else{int i=rnd(&R)%19;k=SIDE[i][0];l=SIDE[i][1]+rnd(&R)%(SIDE[i][2]-SIDE[i][1]+1);if(g->cast&&rnd(&R)%40==0){k=0x20;l=4;}
     if(g->boss>=0&&rnd(&R)%10<5){int d=(int8_t)s.ram[0x3C+g->boss]*256+s.ram[0x4E +g->boss]>(int8_t)s.ram[0x3B]*256+s.ram[0x4D]?1:2;k=(k&~3)|d;}
     if(g->tx!=-1&&g->boss<0&&rnd(&R)%10<6){int x=(int)(int8_t)s.ram[0x3B]*256+s.ram[0x4D];int d=g->tx>x?1:2;k=(k&~3)|d;
       if(g->ty>=0&&abs(g->tx-x)<12&&rnd(&R)%4){k=g->ty<s.ram[0x29]?8:4;l=30;}}
     if(k!=0xFF&&(k&0xC0)&&nr&&(pad[nr-1]&k&0xC0)){pad[nr]=k&~0xC0;len[nr]=2;for(int z=0;z<2;z++){assist(&s);if(!update(&s,k&~0xC0))goto out;j->ups++;dep++;}nr++;if(nr>=22)break;}}
   if(k==0xFF){                                          // talk until it is over: B only while the text is there
    int z=0,ok=1;for(;z<1100&&nr<94&&s.ram[0x74C]>=2;z++){int b2=s.ram[0x74C]>=2&&s.ram[0x524]>=7&&z%30<4?0x40:0;if(!nr||pad[nr-1]!=b2||len[nr-1]==255){pad[nr]=b2;len[nr++]=0;}
     assist(&s);ok=update(&s,b2);j->ups++;len[nr-1]++;dep++;if(!ok||s.ram[0x736]!=mode0||s.ram[0x561]!=room0)goto out;if(!g->term&&all(s.ram,g))goto won;if(dep>=*j->best_dep)goto out;}
    if(z>=1100||s.ram[0x524])goto out;l=0;k=0;}
   pad[nr]=k;len[nr]=0;nr++;
   for(int z=0;z<l;z++){assist(&s);int ok=update(&s,k);j->ups++;len[nr-1]++;dep++;
    int gone=!ok||s.ram[0x736]!=mode0||s.ram[0x561]!=room0;
    if(gone&&g->term&&ok&&!all(s.ram,g)){for(int e=0;e<400&&ok&&!all(s.ram,g);e++){assist(&s);ok=update(&s,0);}}
    if(gone?(g->term&&all(s.ram,g)&&!anybad(s.ram,g)):(!g->term&&all(s.ram,g))){won:;
      // write the way: runs from the start
      int st[4096],ns=0;for(int c=cur;c>0;c=a[c].parent)st[ns++]=c;int o=0;
      while(ns--){Node*q2=a+st[ns];for(int i=0;i<q2->nr&&o+2<j->cap;i++){j->out[o++]=q2->pad[i];j->out[o++]=q2->len[i];}}
      for(int i=0;i<nr&&o+2<j->cap;i++){j->out[o++]=pad[i];j->out[o++]=len[i];}
      if(dep<*j->best_dep){*j->best_dep=dep;j->res=o;j->mine=dep;j->last=s;if(*j->found==0)*j->found=t1.tv_sec-t0.tv_sec+(t1.tv_nsec-t0.tv_nsec)*1e-9+1e-6;}goto out;}
    if(gone||anybad(s.ram,g)||dep>=*j->best_dep)goto out;}
   u64 ky=key(&s,s0,g);int h=ky%H;while(tab[h]>=0&&a[tab[h]].key!=ky)h=(h+1)%H;
   int id=tab[h];int fresh=id<0;
   if((fresh&&n<g->maxnodes)||(!fresh&&id&&dep+6<a[id].depth&&id!=cur)){
     // a shorter way must not make a circle
     if(n>=g->maxnodes)continue;
     id=n++;tab[h]=id;a[id].visits=0;a[id].hi=0;               // a shorter way gets a spot of its own: others start from the old one
     Node*q2=a+id;memcpy(q2->ram,s.ram,2048);memcpy(q2->lo,s.sram,1024);
     if(memcmp(s.sram+1024,s0->sram+1024,7168)){if(!q2->hi)q2->hi=malloc(7168);memcpy(q2->hi,s.sram+1024,7168);}else if(q2->hi){free(q2->hi);q2->hi=0;}
     q2->bank=s.bank;q2->shift=s.shift;q2->bits=s.bits;q2->poll=s.poll;q2->parent=cur;q2->depth=dep;q2->key=ky;q2->prog=progress(s.ram,g);memcpy(q2->pad,pad,96);memcpy(q2->len,len,96);q2->nr=nr;
     if(q2->prog>j->best)j->best=q2->prog;
     cur=id;nr=0;}
  }
  out:;}
 end:j->nodes=n;for(int i=0;i<n;i++)free(a[i].hi);free(a);free(tab);return 0;}
int search(const St*s0,const Goal*g,u32 seed,u8*out,int cap,long*info,St*last){volatile int stop=0,bd=1<<30;volatile double fnd=0;Job j[8];pthread_t t[8];int k=g->seeds;
 for(int i=0;i<k;i++){j[i]=(Job){s0,g,seed+i*77+1,&stop,&bd,&fnd,malloc(cap),cap};pthread_create(t+i,0,work,j+i);}
 int r=-1;info[0]=info[1]=0;info[2]=-1<<30;for(int i=0;i<k;i++){pthread_join(t[i],0);if(j[i].res>=0&&j[i].mine==bd){r=j[i].res;memcpy(out,j[i].out,r);*last=j[i].last;}info[0]+=j[i].nodes;info[1]+=j[i].ups;if(j[i].best>info[2])info[2]=j[i].best;free(j[i].out);}
 return r;}
