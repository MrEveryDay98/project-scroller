"""The whole game in order, in stages that are saved: WORK=folder python3 run.py [stop after the stage that begins with this]. Run again to go on
where it stopped. The stages are the notes of a play-through: places, rooms, what to fetch, and what the game keeps of it."""
import sys,time
T0=time.time()
from quest import *
STAGES=[]
def stage(f): STAGES.append(f);return f
R=lambda b,a: b.m[0xC000+a]
def need(x,what):
    if not x: raise SystemExit('stage stops: '+what)
@stage
def a_shield(b):
    b.script("300 10:S 60 10:S 60 10:A 20 10:S 60 10:S 300");b.settle();need(b.leave(),'out');b.travel(0x36,0x2E,'to the first town');need(b.goto(36),'house');need(b.get('Shield',[(0x77B,'!=',0)]),'shield')
@stage
def a_trophy(b):
    b.leave();b.travel(0x20,0x1D,'to the cave of the trophy');need(b.get('the trophy',[(0x798,'&',0x10)],to=(67,160)),'trophy');b.leave()
@stage
def b_container(b):
    b.travel(0x3C,0x10,'to the cave of a magic container');n=R(b,0x783);need(b.get('magic container',[(0x783,'!=',n)],to=(947,112)),'container');b.leave()
@stage
def c_jump(b):
    b.travel(0x24,0x02,'to the second town');need(b.goto(37),'house');need(b.get('Jump',[(0x77C,'!=',0)]),'jump');b.leave()
@stage
def d_palace1(b):
    b.travel(0x2E,0x37,'to the tunnel north');b.leave('L');b.travel(0x20,0x3E,'to the first palace');need(R(b,0x707)==3,'palace')
@stage
def e_palace1b(b): need(b.palace((8,0,147,176),13,{1:(979,96),2:(963,160),3:(51,176)}),'palace 1')
@stage
def f_bagu(b):
    b.spell(1);b.cast=1;need(b.journey(0x4C,0x15,'to Bagu'),'way');need(b.talk('the note of Bagu',31,[(0x79A,'&',8)],304),'note');b.leave()
@stage
def g_saria(b):
    need(b.journey(0x59,0x08,'to the third town'),'way');need(b.talk('the one who lost her mirror',8,[(0x799,'&',8)],784),'mirror')
    need(b.house(7,3) and b.get('the mirror',[(0x799,'&',1)],to=(160,176)),'mirror 2');need(b.house(6,3) and b.get('the man at the river',[(0x796,'&',1)],to=(336,176)),'river')
@stage
def h_life(b): need(b.goto(38),'house');need(b.get('Life',[(0x77D,'!=',0)]),'life')
@stage
def i_bridge(b): need(b.goto(6),'room 6');need(b.leave('L'),'bridge')
@stage
def j_mountain(b):
    b.travel(0x5F,0x0A,'to Death Mountain');need(R(b,0x706)==1,'mountain');need(b.journey(0x40,0x0A,'to the cave of the hammer'),'way')
@stage
def k_hammer(b): need(b.goto(21),'room');need(b.get('the hammer',[(0x78B,'!=',0)],to=(931,160)),'hammer');b.goto(15);need(b.leave('L'),'out')
@stage
def l_container2(b):
    need(b.journey(0x40,0x08,'to the hidden magic container'),'way');n=R(b,0x783);need(b.get('magic container',[(0x783,'!=',n)],to=(403,192)),'container');need(b.leave(),'out')
@stage
def m_harbour(b):
    b.journey(0x25,0x17,'down from the mountain');need(R(b,0x706)==0,'down');need(b.journey(0x4B,0x3C,'to the harbour town'),'way')
@stage
def n_downstab(b):
    need(b.goto(44),'house');need(b.get('the downward thrust',[(0x796,'&',0x10)]),'thrust');need(b.leave(),'out')
@stage
def o_medicine(b):
    need(b.journey(0x45,0x09,'to the cave of the healing water'),'way');need(b.goto(15),'room');need(b.get('the healing water',[(0x79A,'&',0x40)],to=(963,144)),'water');need(b.leave('L'),'out')
@stage
def p_palace2(b): need(b.journey(0x40,0x0B,'to the second palace'),'way')
@stage
def q_palace2b(b): need(b.palace((20,1,147,176),34,{17:(595,128),23:(51,176),28:(963,160),30:(979,160)}),'palace 2')
@stage
def r_fairy(b):
    need(b.journey(0x4B,0x3C,'to the harbour town'),'way');need(b.goto(39),'house');need(b.get('Fairy',[(0x77E,'!=',0)]),'fairy');need(b.leave(),'out')
@stage
def s_palace3(b): need(b.journey(0x62,0x39,'to the palace on the island'),'way')
@stage
def t_palace3b(b): need(b.palace((11,2,867,176),14,{4:(387,192),6:(595,160),7:(291,192),10:(387,128)}),'palace 3')
@stage
def u_raft(b):
    b.journey(0x4D,0x3D,'to the raft')
    for _ in range(1500):
        if R(b,0x706)==2 and R(b,0x736)==5: break
        b.tick()
    b.settle();b.say('after the raft: '+b.where());need(R(b,0x706)==2,'raft')
@stage
def v_fire(b):
    need(b.journey(0x3C,0x17,'to the fifth town'),'way');need(b.talk('the water',13,[(0x79B,'&',1)],544),'water');need(b.goto(40),'house');need(b.get('Fire',[(0x77F,'!=',0)]),'fire');need(b.leave(),'out')
@stage
def w_maze(b):
    need(b.journey(0x28,0x34,'to the bridge to the maze') or R(b,0x706)==1,'bridge')
    b.settle();b.say(b.where());need(b.journey(0x3A,0x3C,'to the palace in the maze'),'way')
P4=((31,3,867,176),28,{16:(291,192),17:(979,128),22:(979,112),25:(979,112),32:(291,192)})
@stage
def x_palace4(b): need(b.palace(*P4,stop=True),'palace 4');b.shut=set();need(b.goto(15),'entrance');need(b.leave('L'),'out')
@stage
def y_child(b):
    need(b.journey(0x3C,0x39,'to the lost child'),'way');z=[R(b,0x700+i) for i in range(0x90,0xA0)];need(b.goto(37),'room')
    need(b.get('the child',[(0x79C,'&',0x20)],to=(963,192)),'child');need(b.leave(),'out')
@stage
def z_container3(b):
    need(b.journey(0x3A,0x29,'to the container in the maze'),'way');n=R(b,0x783);need(b.goto(36),'room');need(b.get('magic container',[(0x783,'!=',n)],to=(451,192)),'container');need(b.leave(),'out')
@stage
def za_darunia(b):
    need(b.journey(0x43,0x28,'back to the bridge') or R(b,0x706)==2,'bridge');b.settle();b.say(b.where());need(b.journey(0x21,0x03,'to the mountain town'),'way')
@stage
def zb_reflect(b):
    need(b.get('the child is home',[(0x79C,'&',1)]),'child');need(b.goto(41),'house');need(b.get('Reflect',[(0x780,'!=',0)]),'reflect')
@stage
def zc_upthrust(b): need(b.goto(45),'house');need(b.get('the upward thrust',[(0x796,'&',4)]),'thrust');need(b.leave(),'out')
@stage
def zd_back(b):
    need(b.journey(0x28,0x34,'to the bridge to the maze') or R(b,0x706)==1,'bridge');b.settle();need(b.journey(0x3A,0x3C,'to the palace in the maze'),'way')
@stage
def ze_palace4b(b):

    need(b.palace(*P4,magic=5),'palace 4')
@stage
def zf_palace5(b):
    b.cast=1;need(b.journey(0x43,0x28,'back to the bridge') or R(b,0x706)==2,'bridge');b.settle();need(b.journey(0x3C,0x3E,'to the palace on the sea'),'way')
@stage
def zg_palace5b(b): need(b.palace((61,4,147,176),41,{37:(531,96),43:(515,64),50:(867,160),52:(51,176),54:(963,128)}),'palace 5')
def face(b,d):                       # turn on the map without leaving the square
    b.settle();b.tick(d,3);b.tick(0,30);b.settle()
@stage
def zh_devil(b):
    need(b.journey(0x49,0x13,'to the river devil'),'way');b.settle()
    for d in (4,):
        b.tick(d,3);b.tick(0,30);b.say(f'in front {R(b,0x563):X}');b.tick(0x40,6);b.tick(0,400);b.settle();b.say('flute played; '+b.where())
    b.picture('devil');b.opened=b.opened|{(0x4A,0x13)}
    need(b.travel(0x4B,0x13,'past the devil'),'past')
@stage
def zi_town(b):
    b.opened=b.opened|{(0x4A,0x13)};need(b.journey(0x51,0x3C,'to the forest of the hidden town'),'way')
    for _ in range(6):
        b.travel(0x51,0x3B);b.travel(0x51,0x3C);b.tick(0,20);b.settle()
        if R(b,0x736)==5: b.tick(0x80,6);b.tick(0,60);b.settle()
        if (0x51,0x3D) in b.squares(): break
    b.picture('town')
    b.say(str((0x51,0x3D) in b.squares()));b.travel(0x51,0x3D,'to the hidden town');b.settle();b.say(b.where());need(R(b,0x707)==2,'town')
@stage
def zj_spell(b):
    n=R(b,0x783);need(b.goto(42),'house');need(b.get('the spell Spell',[(0x781,'!=',0)]),'spell')
@stage
def zk_magickey(b):
    need(b.goto(20),'room 20');b.spell(6);b.cast=6;b.picture('k')
    need(b.get('the house rises',[(0x75C,'==',0)],to=(128,176),secs=10),'page');b.tick(0,20);b.tick(0x20,4);b.tick(0,200);b.settle();b.picture('k2');b.say(b.where());b.cast=1;b.spell(1)
    b.house(20,0);b.say(b.where()+' items '+str([R(b,0x785+i) for i in range(8)]))
@stage
def zl_container4(b):
    need(b.get('the magic key',[(0x78C,'!=',0)],secs=20),'key');need(b.goto(46),'cellar');n=R(b,0x783);need(b.get('magic container',[(0x783,'!=',n)],secs=20),'container');need(b.leave(),'out')
@stage
def zm_palace6(b):
    for _ in range(5):
        need(b.journey(0x64,0x2D,'to the three rocks'),'way');b.tick(0,20);b.settle()
        if R(b,0x736)==5: b.tick(0x40,6);b.tick(0,500);b.settle()
        if (0x66,0x2D) in b.squares(): break
    b.picture('p6');need(b.travel(0x66,0x2D,'to the hidden palace'),'palace');b.say(b.where());need(R(b,0x707)==4,'inside')
@stage
def zn_palace6b(b): need(b.palace((44,5,867,176),58,{}),'palace 6')
@stage
def zo_thunder(b):
    b.cast=1;need(b.journey(0x63,0x22,'to the ruined town'),'way');need(b.goto(43),'house');need(b.get('Thunder',[(0x782,'!=',0)]),'thunder');need(b.leave(),'out')
@stage
def zp_great(b): need(b.journey(0x49,0x04,'to the Great Palace'),'way')
@stage
def zq_inside(b):
    for _ in range(6):
        b.shut=set()
        if b.way(53): break
    need(R(b,0x561)==53,'room of the first boss');b.picture('g53')
@stage
def zr_thunderbird(b):
    b.spell(7);b.cast=7;m=b.m;b.do('wake the boss',goal([(0x728,'!=',0)],to=(700,-1),secs=30),done=lambda:m[0xC728]!=0,tries=3);b.picture('g53b')
    b.say('%s'%[(k,hex(m[0xC0A1+k]),m[0xC0C2+k],m[0xC03C+k]*256+m[0xC04E+k]) for k in range(6) if m[0xC0B6+k]])
    l=[k for k in range(6) if m[0xC0B6+k]==1 and m[0xC0A1+k]>=0x1C];k=max(l,key=lambda k:m[0xC0A1+k])
    need(b.beat(k),'boss');b.tick(0,120);b.settle();b.say('lock %d'%m[0xC728]);need(b.get('the key opens the way',[(0x728,'==',0)],secs=20),'key')
@stage
def zs_shadow(b):
    m=b.m;b.cast=1;b.spell(1);need(b.goto(54),'last room');b.picture('g54');b.save('last')
@stage
def zt_shadow2(b):
    m=b.m
    b.do('wake the shadow',goal([(0x728,'!=',0)],to=(700,-1),secs=20),done=lambda:m[0xC728]!=0,tries=2);b.tick(0,60);b.settle();b.picture('g54b')
    for _ in range(12):
        l=[k for k in range(6) if m[0xC0B6+k]==1 and m[0xC0A1+k]>=0x1C]
        b.say('%s B5 %d'%([(k,hex(m[0xC0A1+k]),m[0xC0C2+k],m[0xC03C+k]*256+m[0xC04E+k]) for k in range(6) if m[0xC0B6+k]],m[0xC0B5]))
        if l: break
        b.tick(0,60);b.settle()
    need(l,'the shadow');k=l[-1];
    for n in (6,4,2): need(b.get(f'the shadow at {n}',[(0xC2+k,'<',n+1)],secs=40,boss=k),'shadow')
    need(b.get('the last blow',[(0xC2+k,'<',1)],secs=40,boss=k),'shadow');b.save('blow')
    b.tick(0,500);b.say('phase %d'%R(b,0x63))
    P=[];l=None;b.settle=lambda *a,**k:True
    for i in range(200):
        b.tick(1 if i<14 and R(b,0xB5)==1 else 0,60);s=('%X'%R(b,0x736),R(b,0x561),R(b,0x76C),R(b,0xB5),R(b,0x4D))
        if s[:4]!=l: b.say('ending %d s: mode %s room %d 76C %d B5 %d x %d'%((i,)+s));l=s[:4]
        if i%5==0: b.pb.tick(1,True);b.frames+=1;P.append(b.pb.screen.image.convert('RGB').copy())
    pickle.dump(P,open(S+'/bot/ending.pkl','wb'))
def main(upto=None):
    b=Quest(tag='run'+(sys.argv[2] if len(sys.argv)>2 else ''));k0=0
    for k,f in enumerate(STAGES):
        if os.path.exists(f'{S}/bot/st_{f.__name__}.pkl'): k0=k+1
    if k0: b.load('st_'+STAGES[k0-1].__name__)
    if os.path.exists(S+'/bot/mid.pkl') and pickle.load(open(S+'/bot/mid.pkl','rb')).get('stage')==STAGES[k0].__name__: b.load('mid');print('from the middle',b.prog)
    b.cast=1
    for f in STAGES[k0:]:
        n=len(b.log);b.settle();b.stage=f.__name__;b.say('--- '+f.__name__);f(b);b.settle()
        b.save('st_'+f.__name__);print('   same',b.same,'different',b.diff,b.first[-1:],flush=True)
        if len(sys.argv)>1 and f.__name__.startswith(sys.argv[1]): break
if __name__=='__main__': main()
