import sys,os
from pyboy import PyBoy
rom=sys.argv[1]; mode=sys.argv[2]; rights=int(sys.argv[3])
S={}
for l in open(rom[:-4]+'.noi'):
    p=l.split()
    if len(p)==3 and p[0]=='DEF': S[p[1][1:]]=int(p[2],16)
names=['PIXEL','JARVIS','8B','ULTRON','MOCHI','ROCKLOBSTER']
def dec(i):
    if i==0: return '-'
    if i==1: return 'POWER ME UP'
    if i==2: return 'MOCHI revive'
    k=i-2; p=(k-1)//6; n=(k-1)%6+1
    return '%s L%d'%(names[p],n) if p<6 else 'id%d'%i
pb=PyBoy(rom,window='null',cgb=True,sound_emulated=False); pb.tick(100,False)
for _ in range(rights): pb.button_press('right'); pb.tick(4,False); pb.button_release('right'); pb.tick(6,False)
if mode=='selb':
    pb.button_press('select'); pb.button_press('b'); pb.tick(4,False); pb.button_release('select'); pb.button_release('b')
m=pb.memory; last=None; out=[]
for t in range(60*80):
    pb.tick(1,False); c=m[S['comm_id']]; st=m[S['stage']]
    if c!=last:
        out.append('%5.1fs st%d %s'%(t/60,st,dec(c))); last=c
    if m[S['bosses_beaten']] and st==0 and t>600: break
print('\n'.join(o for o in out if not o.endswith(' -')))
