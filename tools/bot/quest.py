"""Finding the way: over the map (travel, journey), from room to room (goto, way), into houses, and through a palace with its keys, doors and boss."""
from bot import *
import collections,random
def grid(reg):
    p={0:0x505c,1:0x4000*1+0x264c,2:0x9046}[reg];g=[]                 # region 1: the pointer $A64C
    for _ in range(75):
        r=[]
        while len(r)<64: v=prg[p];r+=[v&15]*((v>>4)+1);p+=1
        g.append(r[:64])
    return g
class Quest(Bot):
    def __init__(s,*a,**k): super().__init__(*a,**k);s.G={}
    def exits(s,q):
        m=s.m
        if m[0xC707]==0 and q>24: return [(63,0)]*4
        return [(m[0xAAFC+q*4+k]>>2,m[0xAAFC+q*4+k]&3) for k in range(4)]
    def door(s,q,p):
        b={1:3,2:3,3:4,4:4,5:5}.get(s.m[0xC707]);v=prg[b*0x4000+0x817+q*4+p] if b==3 else 0;return v>>2,v&3
    def rooms(s,q):
        """[(next room, its page, how, page of the door)]"""
        if s.m[0xC707] in(1,2) and 28<=q<=35 and q==s.m[0xC561]:
            r,p=s.exits(q)[s.m[0xC03B]&3];return [(r,p,'out',None)]
        o=[(r,p,'LDUR'[k],None) for k,(r,p) in enumerate(s.exits(q)) if r!=63 and (r or p)]
        if s.m[0xC707] in(1,2) and (q<25 or q==26): o+=[(s.door(q,p)[0],s.door(q,p)[1],'door',p) for p in range(4) if s.door(q,p)[0] not in(0,63)]
        return o
    def squares(s):
        m=s.m;return {(m[0xAA00+i]&0x7F,m[0xAA3F+i]&0x3F):i for i in range(63) if m[0xAA00+i]&0x7F and m[0xAA3F+i]&0x3F}
    def path(s,ty,tx,extra=()):
        m=s.m;reg=m[0xC706];g=grid(reg);sq=s.squares();free={0,1,2,3,4,5,6,7,8,9,10}|set(extra)|({14} if m[0xC78B] else set())|({13} if m[0xC788] else set());y,x=m[0xC073],m[0xC074];cost={7:3,6:1,5:1,4:1}
        import heapq;best={(y,x):0};prev={};h=[(0,y,x)]
        while h:
            c,y,x=heapq.heappop(h)
            if (y,x)==(ty,tx): break
            if c>best[y,x]: continue
            for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
                a,b=y+dy,x+dx
                if not(30<=a<105 and 0<=b<64): continue
                k=g[a-30][b]
                if (a,b)!=(ty,tx) and ((a,b) in sq and sq[a,b] not in s.passable or (a,b) in s.avoid): continue
                if k not in free and (a,b)!=(ty,tx) and (a,b) not in s.opened: continue
                n=c+({9:.8,7:2.5}.get(k,1))
                if n<best.get((a,b),1e9): best[a,b]=n;prev[a,b]=(y,x);heapq.heappush(h,(n,a,b))
        if (ty,tx) not in prev: return None
        o=[(ty,tx)]
        while o[-1] in prev: o.append(prev[o[-1]])
        return o[::-1]
    def at(s,want): n=s.m[0xC748];return want is not None and want-3<=n<=want
    entry='L';prog=None
    passable=set();avoid=set();opened=set()
    def travel(s,ty,tx,name='',extra=(),enter=True):
        """walk on the map to a square; fights on the way are left at the nearer side"""
        t0=s.frames;fights=0;want=s.squares().get((ty,tx))
        while True:
            s.settle();m=s.m
            if m[0xC736]==11:
                if t0!=s.frames and s.at(want): break
                if fights>12 : raise SystemExit('too many fights')
                fights+=1;s.leavefight();continue
            if (m[0xC073],m[0xC074])==(ty,tx):
                if want is None: break
                g=grid(m[0xC706]);p=[(ty,tx)]
                for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
                    if 30<=ty+dy<105 and 0<=tx+dx<64 and g[ty+dy-30][tx+dx] in(3,4,5,6,7,8,9,10) and (ty+dy,tx+dx) not in s.squares(): p=[(ty,tx),(ty+dy,tx+dx)];break
            else: p=s.path(ty,tx,extra)
            if not p: s.say(f'no way on the map to {ty:X},{tx:X} from {s.where()}');return False
            done=False
            for (ay,ax),(by,bx) in zip(p,p[1:]):
                d=1 if bx>ax else 2 if bx<ax else 4 if by>ay else 8;n=0
                if grid(m[0xC706])[by-30][bx]==14 and m[0xC78B]:                  # a boulder: turn to it and swing the hammer
                    for w in range(5):
                        s.tick(0,30);s.tick(d,4);s.tick(0,24)
                        if m[0xC563]==14 or m[0xC736]!=5: break
                    s.say(f'a boulder; in front: {m[0xC563]:X}');s.tick(0x80,5);s.tick(0,40)
                while (m[0xC073],m[0xC074])!=(by,bx) and m[0xC736]==5 and n<60: s.tick(d);n+=1
                if m[0xC736]!=5: break
                if n>=60: s.avoid=s.avoid|{(by,bx)};s.say(f'square {by:X},{bx:X} is shut');break
                while n<14 and m[0xC736]==5: s.tick(d);n+=1
            t=0
            while m[0xC736]==5 and (m[0xC073],m[0xC074])==(ty,tx) and t<40: s.tick();t+=1
            if m[0xC736]!=5 or (m[0xC073],m[0xC074])==(ty,tx):
                s.settle()
                if m[0xC736]==11 and s.at(want): break
                if m[0xC736]==5 and (m[0xC073],m[0xC074])==(ty,tx): break
        s.entry='L' if s.m[0xC03B]*256+s.m[0xC04D]<512 else 'R'
        s.say(f'{name or "travel"}: {(s.frames-t0)//60} s on the way, {fights} fights; {s.where()}');return True
    def leavefight(s):
        x=s.m[0xC03B]*256+s.m[0xC04D];q=s.m[0xC561]
        for to in ((1040,0),(-10,0)) if x>=512 else ((-10,0),(1040,0)):
            if s.do('leave the fight %X'%s.m[0xC748],goal([(0x736,'==',2),(0x29,'<',200)],term=1,to=(to[0],-1),secs=15),done=lambda:s.m[0xC736]==5,tries=3): return
    def hop(s,nxt,how,page,secs=40,tries=8,arrive=None,**k):
        q=s.m[0xC561];to={'L':(-10,-1),'R':(1030,-1),'U':(-1,-1),'D':(-1,-1),'door':((page or 0)*256+128,-1),'out':(-1,-1)}[how]
        if how in 'UD':
            d='LDUR'.index(how);back=s.exits(nxt)[3-d];page=back[1] if back[0]==q else d       # the lift is where one arrives when coming back; without a way back there is a hole on page 1 or 2
            to=(page*256+116,0 if how=='U' and back[0]==q else 250)
        return s.do(f'room {q} {how} to {nxt}',goal([(0x561,'==',nxt),(0x736,'!=',3)]+([(0x75C,'==',arrive)] if arrive is not None else []),term=1,to=to,secs=secs,watch=(0x793,),**k),done=lambda:s.m[0xC561]==nxt and s.m[0xC736]==11,tries=tries)
    def goto(s,target,avoid=(),**k):
        while s.m[0xC561]!=target:
            q=s.m[0xC561];prev={q:None};todo=[q]
            while todo and target not in prev:
                a=todo.pop(0)
                for r,p,how,dp in s.rooms(a):
                    if r not in prev and (r not in avoid or r==target) and r<63: prev[r]=(a,how,dp);todo.append(r)
            if target not in prev: s.say(f'no way to room {target} from {q}');return False
            c=target
            while prev[c][0]!=q: c=prev[c][0]
            if not s.hop(c,prev[c][1],prev[c][2],**k): return False
        return True
    def get(s,name,conds,to=(-1,-1),secs=40,tries=8,**k):
        return s.do(name,goal(conds,term=0,to=to,secs=secs,**k),done=lambda:all({'==':lambda a,b:a==b,'!=':lambda a,b:a!=b,'>=':lambda a,b:a>=b,'&':lambda a,b:a&b,'<':lambda a,b:a<b}[o](s.m[0xC000+a],v) for a,o,v in conds),tries=tries)
    def leave(s,side=None,secs=40):
        """out to the map: through the nearest room with an open end, or by the side given"""
        s.settle()
        if s.m[0xC736]==5: return True
        if s.m[0xC707]==0:
            k=side or s.entry
            while s.m[0xC736]==11:
                n=s.exits(s.m[0xC561])[0 if k=='L' else 3]
                if n[0]==63 or n==(0,0): break
                if not s.hop(n[0],k,n[1]): break
            for k in (k,)+(('LR'[k=='L'],) if side is None else ()):
                if s.do('out of the cave '+k,goal([(0x736,'==',2),(0x29,'<',200),(0x3B,'s<',1) if k=='L' else (0x3B,'s>=',3)],term=1,to=((-10,-1) if k=='L' else (1040,-1)),secs=secs),done=lambda:s.m[0xC736]==5,tries=4): return True
            return False
        for _ in range(20):
            q=s.m[0xC561];x=s.m[0xC03B]*256+s.m[0xC04D];e=s.exits(q);ends=[k for k in(0,3) if e[k][0]==63 and (side is None or 'L..R'[k]==side)]
            if ends:
                k=min(ends,key=lambda k:x if k==0 else 1024-x)
                return s.do('out to the map',goal([(0x736,'==',2),(0x29,'<',200)],term=1,to=((-10,-1) if k==0 else (1040,-1)),secs=secs),done=lambda:s.m[0xC736]==5)
            prev={q:None};todo=[q];hit=None
            while todo and hit is None:
                a=todo.pop(0)
                for r,p,how,dp in s.rooms(a):
                    if r not in prev and r<63:
                        prev[r]=(a,how,dp);todo.append(r)
                        if any(s.exits(r)[k][0]==63 and (side is None or 'L..R'[k]==side) for k in(0,3)): hit=r;break
            if hit is None: s.say(f'no way out of room {q}');return False
            c=hit
            while prev[c][0]!=q: c=prev[c][0]
            if not s.hop(c,prev[c][1],prev[c][2]): return False

    def reach(s,start,no=()):
        """rooms by their distance, over the ways that are not known to be shut"""
        d={start:0};todo=[start]
        while todo:
            a=todo.pop(0)
            for r,p,how,dp in s.rooms(a):
                if r not in d and r<63 and (a,r) not in s.shut and (s.m[0xC707],a,r) not in s.walls: d[r]=d[a]+1;todo.append(r)
        return d
    shut=set();walls=set()
    routes={(5,44,45):[(300,70),(400,160),(700,160),(860,160),(860,80)]}
    def follow(s,r):
        s.spell(3);s.cast=3;ok=True
        for x,y in r:
            p,l=x>>8,x&255;ok=s.do(f'by {x},{y}',goal([(0x3B,'==',p),(0x4D,'>=',max(0,l-20)),(0x4D,'<',min(255,l+20)),(0x29,'>=',y-22),(0x29,'<',y+22)],to=(x,y),secs=25),tries=4)
            if not ok: break
        return ok
    def way(s,target,secs=15,tries=2):
        """to a room; a way that is not found is marked shut and another one tried"""
        s.settle()
        while s.m[0xC561]!=target:
            q=s.m[0xC561];prev={q:None};todo=[q]
            while todo and target not in prev:
                a=todo.pop(0)
                for r,p,how,dp in s.rooms(a):
                    if r not in prev and r<63 and (a,r) not in s.shut and (s.m[0xC707],a,r) not in s.walls: prev[r]=(a,how,dp);todo.append(r)
            if target not in prev: return False
            c=target
            while prev[c][0]!=q: c=prev[c][0]
            if prev[c][1] in 'LR':
                col=0 if prev[c][1]=='L' else 3*0xD0+15;d=bytes(s.m[0xA000:0xA340]);v={d[col+16*y] for y in range(11)};wall=len(v)==1 and v!={0x42} and v!={0x40}
                if wall: s.walls=s.walls|{(s.m[0xC707],q,c)};s.shut=s.shut|{(q,c)};continue
            if (s.m[0xC707],q) in s.guards-s.beaten: s.guard();s.beaten=s.beaten|{(s.m[0xC707],q)}
            rt=s.routes.get((s.m[0xC707],q,c))
            if rt and s.follow(rt) and s.hop(c,prev[c][1],prev[c][2],secs=25,tries=3): s.cast=1;s.spell(1);s.save('mid');continue
            if not s.hop(c,prev[c][1],prev[c][2],secs=secs,tries=tries):
                if s.m[0xC561]==q and s.m[0xC77E]:      # a fairy flies up, and fits through a lock
                    s.spell(3);o=s.cast;s.cast=3;k=s.hop(c,prev[c][1],prev[c][2],secs=25,tries=2);s.cast=o;s.spell(o)
                    if k: continue
                if s.m[0xC561]==q: s.shut=s.shut|{(q,c)}
            else: s.save('mid')
        return True
    def beat(s,k):
        """a boss, in pieces: a part of its life at a time"""
        m=s.m;kind=m[0xC0A1+k];lives=m[0xC700];dry=[(0x29,'<',162)] if (m[0xC707],m[0xC561])==(4,58) else []       # lava below: a blow while falling into it is no blow
        for _ in range(40):
            s.settle();n=m[0xC0C2+k]
            if m[0xC700]!=lives: s.say('a life lost');return False
            if m[0xC0B6+k]!=1 or m[0xC0A1+k]!=kind: return True
            if s.cast==7 and n<0xA8: s.spell(1);s.cast=1                 # Thunder only opens its guard: a last blow by Thunder leaves no key
            if n>60:
                if not s.get(f'boss {kind:X} below {n-30}',[(0xC2+k,'<',n-30)]+dry,secs=30,boss=k,tries=4): return False
            elif not s.get('the boss is beaten',[(0xB6+k,'!=',1)]+dry,secs=60,boss=k): return False
        return False
    def guard(s):
        m=s.m;s.beaten=s.beaten|{(m[0xC707],m[0xC561])}
        if not s.do('wake the guard',goal([(0x728,'!=',0)],to=(700,-1),secs=20),done=lambda:m[0xC728]!=0,tries=2):
            s.settle();s.tick(0,30)                                       # it can wake an update after the last look
            if not m[0xC728]: return
        for _ in range(8):
            s.settle();s.tick(0,30);s.settle()
            l=[k for k in range(6) if m[0xC0B6+k]==1 and m[0xC0A1+k]>=8 and abs(m[0xC03C+k]*256+m[0xC04E+k]-m[0xC03B]*256-m[0xC04D])<256]
            if not m[0xC728] or not l: break
            k=max(l,key=lambda k:m[0xC0A1+k]);s.say(f'shut in with {m[0xC0A1+k]:X} life {m[0xC0C2+k]}');s.get('beaten',[(0xB6+k,'!=',1)],secs=60,boss=k)
    guards={(4,44),(4,53)};beaten=set()
    def palace(s,item,boss,keyrooms,stop=False,magic=None):
        """item: (room, code, x, y)"""
        s.settle();m=s.m;places0=m[0xC794];P=s.prog=s.prog if s.prog and s.prog['boss']==boss else dict(boss=boss,todo=dict(keyrooms),got=False);todo=P['todo'];got=P['got'];s.shut=set()
        while True:
            q=m[0xC561];d=s.reach(q)
            want=[('key',r) for r in todo if r in d]+([] if got else [('item',item[0])] if item[0] in d else [])
            if got and not[r for r in todo if r in d] and (stop or boss in d and s.way(boss)): break
            if not want: s.say(f'nothing left in reach from {q}; shut {s.shut}');s.shut=set();s.tries_=getattr(s,'tries_',0)+1
            if s.__dict__.get('tries_',0)>3: raise SystemExit('stuck in the palace')
            if not want: continue
            k,r=min(want,key=lambda w:d[w[1]])
            if not s.way(r): s.save('mid');continue
            n=m[0xC793]
            if k=='key':
                x,y=todo[r]
                if (m[0xC707],r)==(4,17) and m[0xC706]==1: s.get('up through the blocks',[(0x29,'<',114),(0x3B,'==',3)],to=(840,110),secs=25,tries=3)
                if s.get(f'key in room {r}',[(0x793,'==',n+1)],to=(x,y),secs=12,tries=2): del todo[r]
                else:
                    s.spell(3);o=s.cast;s.cast=3;s.get(f'key in room {r} as a fairy',[(0x793,'==',n+1)],to=(x,y),secs=25,tries=3);s.cast=o;del todo[r];s.spell(o)
            elif (s.guard() if (m[0xC707],r) in s.guards else None) or s.get(f'item {item[1]}',[(0x785+item[1],'!=',0)],to=(item[2],item[3]),secs=40): got=P['got']=True
            s.shut=set();s.save('mid')
        if stop: return True
        if magic is not None: s.spell(magic);s.cast=magic
        s.settle();s.say('at the boss');s.save('mid');P['at']=places0
        n0=P.setdefault('start',places0)
        for turn in range(4):
            if P.get('dead') or m[0xC794]!=n0: break
            lives=m[0xC700]
            s.do('wake the boss',goal([(0x728,'!=',0)],to=(700,-1),secs=30),done=lambda:m[0xC728]!=0,tries=4)
            big=[k for k in range(6) if m[0xC0B6+k]==1 and m[0xC0A1+k]>=0x1C]
            if big:
                k=max(big,key=lambda k:m[0xC0A1+k]);s.say(f'boss {m[0xC0A1+k]:X} life {m[0xC0C2+k]}');s.beat(k)
            for _ in range(4):
                s.settle();s.tick(0,30);s.settle()
                l=[k for k in range(6) if m[0xC0B6+k]==1 and m[0xC0A1+k]>=8 and abs(m[0xC03C+k]*256+m[0xC04E+k]-m[0xC03B]*256-m[0xC04D])<256]
                if not m[0xC728] or not l: break
                k=max(l,key=lambda k:m[0xC0A1+k]);s.say(f'still shut in with {m[0xC0A1+k]:X} life {m[0xC0C2+k]}');s.get('the second half is beaten',[(0xB6+k,'!=',1)],secs=60,boss=k)
            P['dead']=m[0xC700]==lives;s.save('mid')                      # with a life lost the boss is whole again
        s.get('the crystal is placed',[(0x794,'==',n0-1)],to=(892,150),secs=60)
        for _ in range(400): s.tick(0)
        return s.do('out of the palace',goal([(0x736,'==',2)],term=1,to=(1040,-1),secs=40),done=lambda:m[0xC736]==5)

    def pairs(s):
        """caves that go through: square -> (the other square, the side where one comes out)"""
        m=s.m;by={}
        for i in range(0x2B):
            y,x,c,k=m[0xAA00+i]&0x7F,m[0xAA3F+i]&0x3F,m[0xAA7E+i],m[0xAABD+i]
            if y and not k&0x1F and m[0xAA00+i]!=0x80: by.setdefault(c&63,{})[c>>6]=(y,x)
        o={}
        for r,p in by.items():
            if r in s.nocave: continue
            seen={r:0};todo=[r]                                    # every room behind this mouth
            while todo:
                q=todo.pop(0)
                for n,pg in s.exits(q):
                    if n!=63 and (n or pg) and n not in seen and len(seen)<9: seen[n]=seen[q]+1;todo.append(n)
            for pg,sq in p.items():
                if pg in(0,3): o[sq]=[(by[q][k],q,'L' if k==0 else 'R',seen[q]) for q in seen for k in (0,3) if k in by.get(q,{}) and by[q][k]!=sq]
        return o
    nocave=set();flying={18}
    def journey(s,ty,tx,name='',extra=()):
        """to a square, through as many caves as it takes"""
        for turn in range(40):
            s.settle();m=s.m
            if m[0xC736]==11: s.leave()
            s.cast=1;s.spell(1)
            g=grid(m[0xC706]);sq=s.squares();P=s.pairs();free=set(range(11))|set(extra)|({14} if m[0xC78B] else set())|({13} if m[0xC788] else set());import heapq
            y,x=m[0xC073],m[0xC074];best={(y,x):0};prev={};h=[(0,y,x)]
            while h:
                c,y,x=heapq.heappop(h)
                if (y,x)==(ty,tx): break
                if c>best[y,x]: continue
                todo=[]
                for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
                    a,b=y+dy,x+dx
                    if not(30<=a<105 and 0<=b<64) or (a,b) in s.avoid: continue
                    k=g[a-30][b];w={9:.8,7:2.5}.get(k,1)
                    if (a,b)==(ty,tx): todo.append((a,b,w,None))
                    elif P.get((a,b)): todo+=[o[0]+(45+30*o[3],((a,b),o)) for o in P[a,b]]
                    elif (a,b) in sq and m[0xAABD+sq[a,b]]&0x40 and not m[0xAABD+sq[a,b]]&0x1C: todo.append((a,b,40,((a,b),((a,b),None,None,0))))
                    elif (a,b) in sq and sq[a,b] not in s.passable: continue
                    elif k in free or (a,b) in s.opened: todo.append((a,b,w,None))
                for a,b,w,via in todo:
                    if c+w<best.get((a,b),1e9): best[a,b]=c+w;prev[a,b]=(y,x,via);heapq.heappush(h,(c+w,a,b))
            if (ty,tx) not in prev: s.say(f'no way at all to {ty:X},{tx:X} from {s.where()}');return False
            p=[(ty,tx)];vias=[]
            while p[-1] in prev and p[-1]!=(m[0xC073],m[0xC074]):
                q=prev[p[-1]]
                if q[2]: vias.append(q[2])
                p.append(q[:2])
            if not vias: return s.travel(ty,tx,name,extra)
            (a,b),(o,room,side,_)=vias[-1]
            s.travel(a,b,f'on the way {name}: a cave',extra);
            if s.m[0xC707]==0 and s.m[0xC561] in s.flying and s.m[0xC77E]: s.spell(3);s.cast=3
            if room is not None and s.m[0xC561]!=room: s.goto(room)
            s.leave(side or 'LR'[s.entry=='L'])
            if (m[0xC073],m[0xC074])!=o and m[0xC736]==5 and (m[0xC073],m[0xC074])==(a,b): s.say(f'came out where it went in: {a:X},{b:X}')
        return False
    def talk(s,name,room,conds,x,**k):
        return s.goto(room) and s.get(name,conds,to=(x,176),**k)

    def spell(s,n):
        """choose a spell in the pause menu"""
        m=s.m;s.settle()
        if m[0xC749]==n or not m[0xC77B+n]: return m[0xC749]==n
        s.tick(0x10,4)
        for _ in range(300):
            s.tick()
            if m[0xCBF0]==4: break
        s.tick(0,10)
        for _ in range(24):
            if m[0xC749]==n and m[0xCBF3]==0: break
            s.tick(4,3);s.tick(0,9)
        ok=m[0xC749]==n;s.settle();s.say(f'chose spell {n}: {ok}');return ok

    def house(s,room,page,**k):
        """through the door on this page of this street"""
        r,p=s.door(room,page);return s.goto(room) and s.hop(r,'door',page,arrive=p,**k)
