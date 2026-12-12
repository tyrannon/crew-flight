import sys
from pyboy import PyBoy
from PIL import Image
rom=sys.argv[1]
S={}
for l in open(rom[:-4]+'.noi'):
    p=l.split()
    if len(p)==3 and p[0]=='DEF': S[p[1][1:]]=int(p[2],16)
pb=PyBoy(rom,window='null',cgb=True,sound_emulated=False); pb.tick(100,False)
m=pb.memory
def grab(n, step=2):
    fr=[]
    for _ in range(n): pb.tick(step,True); fr.append(pb.screen.image.convert('RGB').resize((320,288),0))
    return fr
def gif(fr,name): fr[0].save(name,save_all=True,append_images=fr[1:],duration=33*2,loop=0,optimize=True)
# attract: wait for first drone kill
t=0; ds0=m[S['drones_shot']]
while m[S['drones_shot']]==ds0 and t<60*30: pb.tick(1,False); t+=1
pb.tick(1,False)
# back up is impossible; record the next 7 s (next waves)
gif(grab(210),'clip_drones.gif')
while m[S['stage']]!=1 and t<60*120: pb.tick(1,False); t+=1
gif(grab(330),'clip_boss.gif')
print('ok')
