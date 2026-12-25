"""The game played on the build from power-on, every update compared with the 6502 program. The way through each room is searched with that
program (search.c), many thousand times faster than an emulator, from the build's own memory; the buttons are then pressed on the build.
WORK is a folder with patched.nes, scroller.gbc and scroller.gbc.json (link.py makes the last two)."""
import sys,io,os,json,time,shutil,subprocess,ctypes as C,pickle
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.environ.get("WORK", "build"); os.makedirs(S + "/bot", exist_ok=True)
sys.path[:0] = [HERE + "/..", HERE + "/../.."]
from pyboy import PyBoy
from options import repair
if not os.path.exists(S + "/bot/search.so"): subprocess.run(["cc", "-O3", "-march=native", "-shared", "-fPIC", "-w", HERE + "/search.c", "-o", S + "/bot/search.so", "-lm", "-lpthread"], check=True)
L = C.CDLL(os.path.abspath(S + "/bot/search.so")); prg = repair(open(S + "/patched.nes", "rb").read())[16:0x20010]; L.setprg(prg)
class Cond(C.Structure): _fields_=[('addr',C.c_uint16),('op',C.c_uint8),('val',C.c_uint8)]
class Goal(C.Structure): _fields_=[('c',Cond*8),('n',C.c_int),('term',C.c_int),('tx',C.c_int),('ty',C.c_int),('watch',C.c_uint16*6),('nw',C.c_int),('bad',Cond*8),('nb',C.c_int),('boss',C.c_int),('cast',C.c_int),('secs',C.c_double),('maxnodes',C.c_int),('seeds',C.c_int)]
OPS={'==':0,'!=':1,'>=':2,'&':3,'<':4,'s<':5,'s>=':6}
KEYS={1:'right',2:'left',4:'down',8:'up',0x10:'start',0x20:'select',0x40:'b',0x80:'a'};SIZE=2048+8192+4
def goal(conds,term=0,to=(-1,-1),watch=(),bad=(),cast=0,boss=-1,secs=20,nodes=20000,seeds=4):
    g=Goal();g.n=len(conds);g.term=term;g.tx,g.ty=to;g.nw=len(watch);g.nb=len(bad);g.cast=cast;g.boss=boss;g.secs=secs;g.maxnodes=nodes;g.seeds=seeds
    for i,(a,o,v) in enumerate(conds): g.c[i]=Cond(a,OPS[o],v)
    for i,(a,o,v) in enumerate(bad): g.bad[i]=Cond(a,OPS[o],v)
    for i,a in enumerate(watch): g.watch[i]=a
    return g
class Bot:
    def __init__(s,rom=S+'/scroller.gbc',tag='bot'):
        r=f'{S}/bot/{tag}.gbc'
        for x in('','.json'):shutil.copy(rom+x,r+x)
        if os.path.exists(r+'.ram'): os.remove(r+'.ram')
        s.pb=PyBoy(r,window="null",sound_emulated=False,cgb=True);s.pb.set_emulation_speed(0);s.m=s.pb.memory;s.held=0;s.movie=[];s.frames=0;s.ups=0;s.same=s.diff=0;s.first=[];s.sim=None;s.calm=0;s.here=None;s.last=None;s.usedpad=None;s.log=[];s.assist=1;s.seed=1;s.cast=-1;s.debug=0
        nm=json.load(open(r+'.json'))['names'];s.rf=s.pb.register_file;s.cur=0;s.q=[];s.read=False;s.stop=None
        s.pb.hook_register(0,nm['frame_end'],s.end,None);s.pb.hook_register(0,nm['k8'],s.poll,None)
    def poll(s,_): s.rf.A=s.cur;s.read=True;s.used=s.cur;s.fromq=bool(s.q)                    # the buttons, at the moment when the game asks for them
    def end(s,_):
        m=s.m
        if m[0xCAF8]==s.last: return
        s.last=m[0xCAF8];s.ups+=1
        if s.read:
            if s.movie and s.movie[-1][0]==s.used: s.movie[-1][1]+=1
            else: s.movie.append([s.used,1])
            if s.q and s.fromq:
                s.q.pop(0)
                if s.stop!=(m[0xC736],m[0xC561]): s.q=[]
                s.cur=s.q[0] if s.q else 0
        s.read=False
        s.usedpad=m[0xC0F7];here=(m[0xC736],m[0xC561]);ram=bytes(m[0xC000:0xC800])
        if here!=s.here or m[0xFFA1] or m[0xCBF0]: s.calm=6
        s.here=here
        if s.calm: s.calm-=1;s.sim=None
        elif here[0] in(5,11):
            if s.sim is None: s.sim=s.state()
            else:
                ok=L.update(s.sim,ram[0xF7]);s.same+=1;d=[a for a in range(0x800) if ram[a]!=s.sim.raw[a] and not 0x180<=a<0x200 and a not in(0xC,0xD,0xE,0xF)] if ram[:0x180]!=s.sim.raw[:0x180] or ram[0x200:]!=s.sim.raw[0x200:0x800] else []
                if d and ok:
                    s.diff+=1
                    if len(s.first)<20: s.first.append((s.ups,here,[(hex(a),ram[a],s.sim.raw[a]) for a in d[:5]]))
                if d or not ok: s.sim=s.state()
        else: s.sim=None
        if s.assist and here[0] in(5,11):
            m[0xC774]=0xFF;m[0xC773]=0xFF
            if s.sim: s.sim[0x774]=b'\xff';s.sim[0x773]=b'\xff'
    def state(s): m=s.m;return C.create_string_buffer(bytes(m[0xC000:0xC800])+bytes(m[0xA000:0xC000])+bytes([m[0xFF85],0,0,0]),SIZE)
    def tick(s,pad=0,n=1):
        for _ in range(n):
            if not s.q: s.cur=pad
            s.pb.tick(1,False);s.frames+=1
        if s.m[0xCAFF]==0xEE: raise SystemExit('CRASH at frame %d %s'%(s.frames,s.where()))
    def ready(s): m=s.m;return m[0xC736] in(5,11) and not m[0xFFA1] and s.sim is not None and m[0xCBF0]==0
    def settle(s,limit=2500):
        """until the game can be played: loadings, talk, the pause menu"""
        t=0;m=s.m
        while t<limit:
            if m[0xCBF0]==4 or m[0xC736] in(5,11) and not m[0xFFA1] and m[0xC524] and m[0xC74C]==0 and m[0xCBF0]==0 and m[0xC567]==0 and t%60>50: s.tick(0x10,4);s.tick(0,30);t+=34;continue
            if m[0xC736]==11 and m[0xC74C]>=2 and not m[0xFFA1]:
                s.tick(0x40 if m[0xC524]>=7 else 0,4);s.tick(0,12);t+=16;continue
            if s.ready() and not(m[0xC736]==11 and m[0xC524]): return True
            s.tick();t+=1
        return s.ready()
    def where(s): m=s.m;return ('map region %d at %X %X'%(m[0xC706],m[0xC073],m[0xC074])) if m[0xC736]==5 else 'mode %X world %d region %d room %d x %d y %d'%(m[0xC736],m[0xC707],m[0xC706],m[0xC561],m[0xC03B]*256+m[0xC04D],m[0xC029])
    def plan(s,g):
        out=(C.c_uint8*65536)();info=(C.c_long*3)();last=C.create_string_buffer(SIZE);st=s.snap();s.seed+=1;n=L.search(st,C.byref(g),s.seed*1000,out,65536,info,last)
        s.info=tuple(info);return None if n<0 else [(out[i],out[i+1]) for i in range(0,n,2)]
    def play(s,way):
        """press the way's buttons, one for each update; False when an update saw something else"""
        s.stop=(s.m[0xC736],s.m[0xC561]);s.q=[q for p,n in way for q in ([p]*n if p!=255 else [0x40 if z%24<4 else 0 for z in range(4*n)])];s.cur=s.q[0] if s.q else 0;d=s.diff
        while s.q: s.tick()
        s.tick();return s.diff==d
    def snap(s):
        """the game's memory after the update that is under way"""
        st=C.create_string_buffer(s.sim.raw,SIZE)
        if s.read:
            L.update(st,s.used)
            if s.assist: L.assist(st)
        return st
    def do(s,name,g,done=None,tries=8,settle=True):
        t0=time.time();w=None
        for i in range(tries):
            if settle and not s.settle(): raise SystemExit(f'{name}: never ready {s.where()}')
            if done and done(): break
            if s.cast>=0 and s.m[0xC749]==s.cast: g.cast=1
            w=s.plan(g)
            if w is None: s.save('fail');s.say(f'{name}: no way found, spots {s.info[0]} steps {s.info[1]} best {s.info[2]} from {s.where()}');g.secs=min(g.secs*1.5,90);continue
            s.lastplan=w;s.lastdiff=s.diff;s.save('pre') if s.debug else None;ok=s.play(w)
            if s.diff!=s.lastdiff: s.say(f'  !! the build and the program differ: {s.first[-1:]}')
            s.settle()
            if ok and (done is None or done()): break
        else: s.say(f'FAILED {name} {s.where()}');return False
        s.say(f'{name}: {sum(n for _,n in w) if w else 0} steps, found in {time.time()-t0:.1f} s; now {s.where()}');return True
    def say(s,x): x=f'[{s.frames//3600}:{s.frames//60%60:02d}] {x}';print(x,flush=True);s.log.append(x)
    def script(s,t):
        for p in t.split(): n,_,k=p.partition(':');s.tick(sum({'R':1,'L':2,'D':4,'U':8,'S':16,'E':32,'B':64,'A':128}[c] for c in k),int(n))
    def save(s,name):
        b=io.BytesIO();s.pb.save_state(b);pickle.dump(dict(state=b.getvalue(),movie=s.movie,frames=s.frames,ups=s.ups,same=s.same,diff=s.diff,first=s.first,log=s.log,held=s.held,seed=s.seed,entry=s.__dict__.get('entry','L'),prog=s.__dict__.get('prog'),walls=s.__dict__.get('walls',set()),stage=s.__dict__.get('stage')),open(f'{S}/bot/{name}.pkl','wb'))
    def load(s,name):
        d=pickle.load(open(f'{S}/bot/{name}.pkl','rb'));s.pb.load_state(io.BytesIO(d['state']))
        for k in('movie','frames','ups','same','diff','first','log','held','seed'): setattr(s,k,d[k])
        for k in('entry','prog','walls','stage'):
            if k in d: setattr(s,k,d[k])
        s.sim=None;s.calm=3;s.last=None
    def picture(s,name): s.pb.tick(1,True);s.frames+=1;s.pb.screen.image.convert('RGB').save(f'{S}/bot/{name}.png')
if __name__=='__main__':
    b=Bot();b.script("300 10:S 60 10:S 60 10:A 20 10:S 60 10:S 300");b.settle();print(b.where())
    b.do('leave the first room',goal([(0x736,'!=',11)],term=1,to=(1100,-1),secs=20),done=lambda:b.m[0xC736]==5)
    b.save('s0');print(b.same,b.diff,b.first)
