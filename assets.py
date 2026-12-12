"""Bake tile data and clipped octagon edges so the CPU only walks visible pixels."""
import math
import random

world_file=open('build/world.h','w')
tiles_file=open('build/tiles.h','w')
def array(name,data,kind='uint8_t'):
    dest=(world_file if name in ('edges','starts','sky','bars','poses','orbit','sine','depth','ship_pal','face_pal')
          else tiles_file if name in ('ship','face','font','box','bubble','wall','heart','sunset','aurora') else None)
    if dest: print('extern const',kind,name+'[];')
    print('const' if dest else 'static const',kind,name+'[] = {',file=dest)
    for i in range(0,len(data),24):
        print(','.join(map(str,data[i:i+24]))+',',file=dest)
    print('};',file=dest)

def tiles(grid):
    for y in range(0,len(grid),8):
        for x in range(0,len(grid[0]),8):
            for line in grid[y:y+8]:
                for plane in (0,1):
                    yield sum(((v>>plane)&1)<<(7-i) for i,v in enumerate(line[x:x+8]))

sky=[[0]*128 for _ in range(80)]
rng=random.Random(29)
for i in range(41):
    x,y=rng.randrange(128),rng.randrange(28)
    sky[y][x]=3 if i%5==0 else 1
    if i%14==0 and 0<x<127 and 0<y<27:
        sky[y][x-1]=sky[y][x+1]=sky[y-1][x]=sky[y+1][x]=1
for x in range(128):
    sky[31][x]=1
    if x%4==0: sky[33][x]=1
for y in range(35,80):
    for i in range(-10,11):
        x=round(64+i*(y-31)*.6)
        if 0<=x<128: sky[y][x]=1
pixels=list(tiles(sky))
array('sky',pixels)
# The sky ends above the first moving grid row. Only the low plane
# is scenery, leaving both high-plane colours available for wires.
dusk=[[int((x-63.5)**2+(31-y)**2<=24**2) for x in range(128)] for y in range(32)]
for y,x,length in [(5,9,17),(6,18,17),(10,92,29),(11,87,16),
                   (18,2,27),(19,20,19),(23,99,22),(24,106,21)]:
    dusk[y][x:x+length]=[1]*length
dusk[31]=[1]*128
array('sunset',list(tiles(dusk)))
stars=[i for i in range(1,len(pixels),2) if pixels[i]]
array('stars',stars,'uint16_t')
print('#define STAR_COUNT',len(stars))
def row(y): return (y//8)*256+2*(y%8)

array('bars',[row(31+round(240/(d-p))) for p in range(12) for d in range(16,65,12)],'uint16_t')

paths=[(-24,19),(0,31),(24,19),(0,12)]
edges=[]
starts=[]
for index,(dx,dy) in enumerate(paths+[paths[3]]):
    for t in range(48):
        starts.append(len(edges))
        scale=14/(49-t)
        x,y=64+round(dx*scale),31+round(dy*scale)
        r=round(16*scale)
        s=round(r*.4142)
        points=[(-s,-r),(s,-r),(r,-s),(r,s),(s,r),(-s,r),(-r,s),(-r,-s)]
        if index==4:
            q=round(23*scale)
            points=[(0,-q),(q,0),(0,q),(-q,0)]
        spans=[]
        for (a,b),(c,d) in zip(points,points[1:]+points[:1]):
            n=max(abs(c-a),abs(d-b))
            u,v=(c-a)//n,(d-b)//n
            # Intersect the integer step interval with both viewport slabs.
            lo,hi=0,n
            for start,step,end in ((x+a,u,127),(y+b,v,79)):
                if step>0: lo,hi=max(lo,-start),min(hi,end-start)
                elif step<0: lo,hi=max(lo,start-end),min(hi,start)
                elif not 0<=start<=end: hi=-1
            if lo<hi:
                X,Y=x+a+lo*u,y+b+lo*v
                assert 0<=X<128 and 0<=Y<80
                assert 0<=X+(hi-lo)*u<128 and 0<=Y+(hi-lo)*v<80
                addr=0xc801+row(Y)+2*(X&248)
                spans.append([addr>>8,addr&255,128>>(X&7),hi-lo+1,u&255,v&255])
        # Retire the gate when only a disconnected remnant would remain.
        if r<=48 and len(spans)>1 and (t<=35 or any(0<=x+a<128 and 0<=y+b<80 for a,b in points)):
            for span in spans: edges.extend(span)
        edges.append(255)
array('starts',starts,'uint16_t')
array('edges',edges)
array('targets',[v for dx,dy in paths for v in (64+dx,31+dy)])
# Four sizes, four rotation steps. Each radial rib has a folded tip.
poses=[]
for r in (3,5,7,9):
    for frame in range(4):
        theta=frame*math.pi/8
        poses.extend([r,round(r*math.cos(theta)),round(r*math.sin(theta)),
                      round(r*math.cos(theta*2)*.65)&255])
array('poses',poses)
array('depth',[min(3,i//9) for i in range(36)])
array('sine',[round(12*math.sin(i*math.pi/16)) for i in range(32)],'int8_t')
orbit=[round(5*math.sin(i*math.pi/32)) for i in range(64)]
array('orbit',orbit,'int8_t')

from crew import frames
for name,face in [('ship',False),('face',True)]:
    data,pal=[],[]
    for poses in frames(face):
        colors=sorted({p for grid in poses for r in grid for p in r if p[3]})
        assert len(colors)<=3
        pal.append(0)
        pal.extend(sum((c[i]>>3)<<(5*i) for i in range(3)) for c in colors)
        pal.extend([0]*(3-len(colors)))
        for grid in poses:
            data.extend(tiles([[colors.index(p)+1 if p[3] else 0 for p in r] for r in grid]))
    array(name,data)
    array(name+'_pal',pal,'uint16_t')

from glyphs import letters
font=[]
for glyph in letters:
    for n in '0'+glyph+'0':
        font.extend([int(n,16)<<2]*2)
array('font',font+[0]*6+[255,0]+[0]*8)
def square(fn):
    return list(tiles([[fn(x,y) for x in range(32)] for y in range(32)]))
array('box',square(lambda x,y: (3 if x in (1,30) or y in (1,30) else 1)
                   if min(x,y,31-x,31-y)==1 else 0))
def bubble(x,y):
    d=(x-15.5)**2+(y-15.5)**2
    return (3 if x+y<24 else 2) if 215<=d<=247 else (1 if d<215 and 8<x+y<13 else 0)
ring=square(bubble)
array('bubble',[v for i,v in enumerate(ring) if i//16 not in (5,6,9,10)])

# Bind the numbered dialogue directly to its source.
import re
source=open('LINES.md').read()
dialogue=['','POWER ME UP, 8B!','NOT WITHOUT YOU!']
speakers=[0,0,4]
available=[]
alternates=[]
names=('PIXEL','JARVIS','8B','ULTRON','MOCHI','ROCK LOBSTER','PAX','DUET',
       'FRIDAY','DIRECTOR','BOB','KITTY SCOUT','CHATTY','DOT')
def extra(tag,target,who):
    print('#define',tag,len(dialogue))
    dialogue.append(re.search(r'^\+ to '+target+r': (.+)$',source,re.M)[1])
    speakers.append(names.index(who))

for who,name in enumerate(names):
    if who==8: # Keep the original special call IDs.
        extra('FOLLOW_ME','MOCHI','PAX')
        extra('FILE_SAVED','JARVIS','DUET')
    section=source.partition('### '+name+' (')[2].split('###')[0]
    rows=dict(re.findall(r'^([1-6])\. +(.+?) *(?:   \(.*)?$',section,re.M))
    if who<11: assert len(rows)==6,name
    mask=0
    for n in range(1,7):
        options=rows.get(str(n),'').strip().split(' / ')
        if options[0]: mask |= 1 << (n-1)
        dialogue.append(options[0])
        speakers.append(who)
        if name=='DIRECTOR': alternates.append(options[-1])
    available.append(mask)
extra('CALL_IT','Pax','FRIDAY')
extra('NICE_FRAMES','PIXEL','DIRECTOR')
print('#define DIRECTOR_ALT',len(dialogue))
dialogue.extend(alternates)
speakers.extend([names.index('DIRECTOR')]*6)
# The interrupt handler can run while boss stamp ROM is selected.
array('line_owner',speakers)
array('available',available)
print('extern const char * const lines[];')
print('const char * const lines[]={',file=world_file)
for line in dialogue:
    assert len(line)<=20 and set(line)<=set(" ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!,-'.?x"),line
    print('"'+line+'",',file=world_file)
print('};',file=world_file)
array('heart',list(tiles([list(map(int,r)) for r in (
    '01100110','13211221','13222221','12222221',
    '01222210','00122100','00011000','00000000')])))
wall=[[0]*24 for _ in range(16)]
for y in range(16):
    x=7-min(y,15-y)
    wall[y][x]=wall[y][23-x]=1
    if y in (0,15): wall[y][7:17]=[1]*10
array('wall',list(tiles(wall)))

# Boss parts at fighting depth. Match segment's increasing-Y tie break.
# Group masks by canvas page and accumulate layers in increasing HP order.
def stroke(pixels,x,y,u,v):
    if y>v:
        x,y,u,v=u,v,x,y
    dx,dy=abs(u-x),v-y
    n=max(dx,dy)
    err=n//2
    step=1 if u>x else -1
    for i in range(n+1):
        assert 0<=x<128 and 0<=y<80
        addr=0xc801+row(y)+2*(x&248)
        pixels[addr]=pixels.get(addr,0)|(128>>(x&7))
        err-=min(dx,dy)
        if dx>=dy or err<0: x+=step
        if dy>dx or err<0: y+=1
        if err<0: err+=n

def outline(pixels,points):
    for a,b in zip(points,points[1:]+points[:1]):
        stroke(pixels,*a,*b)

stamps=[]
def layer(pixels):
    for page in sorted({a>>8 for a in pixels}):
        group=[(a&255,m) for a,m in pixels.items() if a>>8==page]
        stamps.extend([len(group),page])
        for pair in group: stamps.extend(pair)
    stamps.append(0)

from functools import lru_cache
@lru_cache(None)
def pod(x,y):
    start=len(stamps)
    p={}
    outline(p,[(x-7,y),(x,y-7),(x+7,y),(x,y+7)])
    stroke(p,x-7,y,x+7,y)
    layer(p)
    p={}
    stroke(p,x,y-7,x,y+7)
    layer(p)
    p={}
    outline(p,[(x-3,y),(x,y-3),(x+3,y),(x,y+3)])
    layer(p)
    return start

@lru_cache(None)
def core(x):
    start=len(stamps)
    p={}
    outline(p,[(x-10,42),(x-5,32),(x+5,32),(x+10,42),(x+5,52),(x-5,52)])
    layer(p)
    p={}
    stroke(p,x-5,32,x+5,52)
    stroke(p,x-5,52,x+5,32)
    layer(p)
    return start

offsets=[]
for t,d in enumerate(orbit):
    x,w=64+d,23+orbit[(t+16)&63]
    offsets.extend((pod(x-w,42+d),pod(x+w,42-d),core(x)))
assert len(stamps)+2*len(offsets)<=16384, len(stamps)
with open('build/stamps.h','w') as out:
    for name,data,kind in [('stamps',stamps,'uint8_t'),('offsets',offsets,'uint16_t')]:
        print('extern const',kind,name+'[];')
        print('const',kind,name+'[] = {',file=out)
        for i in range(0,len(data),24):
            print(','.join(map(str,data[i:i+24]))+',',file=out)
        print('};',file=out)

# Pack the opaque title by the screen checker's largest-set-first rule.
from crew import png
screen=png('art/title.png')
assert len(screen)==144 and all(len(row)==160 for row in screen)
def colour(p):
    r,g,b,a=p
    assert a==255
    return r//8+32*(g//8+32*(b//8))
cells=[tuple(colour(p) for row in screen[y:y+8] for p in row[x:x+8])
       for y in range(0,144,8) for x in range(0,160,8)]
palettes=[]
for group in sorted(set(map(frozenset,cells)),key=lambda s:(-len(s),sorted(s))):
    assert len(group)<=4
    for palette in palettes:
        if len(group|palette)<=4:
            palette.update(group)
            break
    else:
        palettes.append(set(group))
assert len(palettes)<=8
base=cells[15*20+4][0]
palettes=[sorted(p,key=lambda c:(c!=base,c)) for p in palettes]
patterns={bytes(16):0}
indices=[]
attrs=[]
for cell in cells:
    n=next(i for i,p in enumerate(palettes) if set(cell)<=set(p))
    grid=[[palettes[n].index(c) for c in cell[j:j+8]] for j in range(0,64,8)]
    data=bytes(tiles(grid))
    index=patterns.setdefault(data,len(patterns))
    indices.append(index%256)
    attrs.append(n+(8 if index<256 else 0))
assert all(palettes[a&7][0]==base for a in attrs[304:316])
assert len(patterns)<=416,len(patterns)
with open('build/title_pixels.h','w') as f:
    print('static const uint8_t pixels[]={',','.join(map(str,b''.join(patterns)[:4096])),'};',file=f)
with open('build/title_map.h','w') as f:
    def table(name,values,t='uint8_t'):
        print('static const',t,name+'[]={',','.join(map(str,values)),'};',file=f)
    if len(patterns)>256:
        print('#define TITLE_EXTRA',len(patterns)-256,file=f)
        table('extra_pixels',b''.join(patterns)[4096:])
    table('title_map',indices)
    table('title_attr',attrs)
    table('title_pal',[c for p in palettes for c in p+[0]*(4-len(p))],'palette_color_t')

# A low-plane curtain. Tile columns select successive phases of the light.
aurora=[[0]*128 for _ in range(32)]
for x in range(128):
    y=round(15+5*math.sin(x/15)+2*math.sin(x/7))
    for j in range(y-2-(x*13%7),y+1):
        if j>=y-2 or (x+j)%3==0: aurora[j][x]=1
    aurora[y+4][x]=aurora[31][x]=1
for x,y in [(9,5),(73,4),(115,6)]:
    for d in range(-3,4):
        aurora[y+d][x]=1
        if abs(d)<3: aurora[y][x+d]=1
array('aurora',list(tiles(aurora)))

# Bake line masks with the same page-run encoder as the original boss.
stamps=[]
with open('build/deep.h','w') as out:
    def table(name,data,kind='uint8_t'):
        print('static const',kind,name+'[]={',file=out)
        for i in range(0,len(data),24):
            print(','.join(map(str,data[i:i+24]))+',',file=out)
        print('};',file=out)
    def polar(i,r):
        a=math.pi*i/24
        return (64+round(r*math.cos(a)),42+round(r*math.sin(a)))
    p={}
    outline(p,[polar(i,24) for i in range(0,48,2)])
    outline(p,[polar(i,10) for i in range(0,48,8)])
    layer(p)
    print('#define SEAL',len(stamps),file=out)
    p={}
    for i in range(0,48,8): stroke(p,64,42,*polar(i,10))
    layer(p)
    lamps=[]
    for i in range(48):
        x,y=polar(i,24)
        lamps.append((x,y,len(stamps)))
        p={}
        outline(p,[(x-4,y-5),(x+4,y-5),(x+4,y+5),(x-4,y+5)])
        layer(p)
        p={}
        outline(p,[(x-2,y),(x,y-3),(x+2,y),(x,y+3)])
        layer(p)
    print('static const struct Lamp {uint8_t x,y; uint16_t mask;} lamps[]={',file=out)
    for entry in lamps: print('{%d,%d,%d},'%entry,file=out)
    print('};',file=out)
    table('ink',stamps)
    # A link stream starts with the priority tile offsets relative to
    # viewport row four, then low-plane addresses and wire bit masks.
    links=[]
    print('static const struct Link {uint8_t x,y,u,v; uint16_t mask;} trail[]={',file=out)
    for age in range(36):
        x=64+round(25*math.sin((age-7)*math.pi/17))
        y=38+age
        u=64+round((x-64)*(age+29)/64)
        v=max(35,31+round((y-31)*(age+29)/64))
        print('{%d,%d,%d,%d,%d},'%(x,y,u,v,len(links)),file=out)
        r=3+age//9
        p={}
        outline(p,[(u-r,v),(u,v-r),(u+r,v),(u,v+r)])
        ribs={}
        stroke(ribs,u-r-2,v,u+r+2,v)
        stroke(ribs,u,v-r,u,v+r)
        tiles_used=sorted({((a>>8)-0xcc)*32+((a>>4)&15) for a in p.keys()|ribs.keys()})
        assert min(tiles_used)>=0 and len(tiles_used)<=9
        links.extend([len(tiles_used),*tiles_used])
        links.extend([len(p),len(p)+len(ribs)])
        for layer_pixels in (p,ribs):
            for addr,mask in layer_pixels.items():
                links.extend([(addr-1)&255,addr>>8,mask,pixels[addr-0xc801]])
    print('};',file=out)
    table('link_ink',links)

# Homeward formation. Keep the same palette indices as the three flight
# sprites. Padding lets every scale use the same six OAM slots.
with open('build/home.h','w') as out:
    def home_array(name,data):
        print('static const uint8_t '+name+'[]={',file=out)
        for i in range(0,len(data),24):
            print(','.join(map(str,data[i:i+24]))+',',file=out)
        print('};',file=out)

    fleet=[]
    for poses in frames(False):
        colors=sorted({p for grid in poses for r in grid for p in r if p[3]})
        for w,h in [(24,16),(18,12),(12,8),(8,6),(4,4)]:
            frame=[[0]*24 for _ in range(16)]
            for y in range(h):
                for x in range(w):
                    p=poses[1][(2*y+1)*8//h][(2*x+1)*12//w]
                    if p[3]: frame[8-h//2+y][12-w//2+x]=colors.index(p)+1
            assert any(map(any,frame))
            fleet.extend(tiles(frame))
    home_array('fleet',fleet)
    extra=[]
    for mark in ('004e40','244442','422224'):
        for n in '0'+mark+'0': extra.extend([int(n,16)<<2]*2)
    home_array('marks',extra)
    banner=[]
    for phrase in ('THE CREW','FLIES HOME'):
        panel=[[0]*128 for _ in range(16)]
        for i,ch in enumerate(phrase):
            if ch==' ': continue
            for y,row in enumerate(letters[11+ord(ch)-65]):
                for x in range(4):
                    if int(row,16)&(8>>x):
                        u=64-len(phrase)*6+2+i*12+x*2
                        for v in (2+y*2,3+y*2):
                            panel[v][u:u+2]=[3 if y<4 else 2]*2
        banner.extend(tiles(panel))
    home_array('banner',banner)

    # Tile-row bands meet at the waterline. Reuse patterns across bands.
    scene=[[0]*160 for _ in range(144)]
    rng=random.Random(12)
    for _ in range(29):
        scene[rng.randrange(32)][rng.randrange(160)]=rng.choice([1,3])
    for x,y,w in [(6,39,28),(21,37,9),(114,46,41),(126,44,12),(39,51,18)]:
        scene[y][x:x+w]=[1]*w
    for y in range(44,64):
        for x in range(60,100):
            if (x-79.5)**2+(y-63)**2<19**2: scene[y][x]=3
    for y in range(64,144):
        if y%3==1:
            w=rng.randrange(4,19)
            scene[y][80-w:80+w]=[2]*(2*w)
        if y%4==0:
            for x in (rng.randrange(46),rng.randrange(105,145)):
                scene[y][x:x+12]=[1]*12
    patterns=[]
    indices=[]
    raw=bytes(tiles(scene))
    for i in range(0,len(raw),16):
        tile=raw[i:i+16]
        if tile not in patterns: patterns.append(tile)
        indices.append(patterns.index(tile))
    assert len(patterns)<=160
    home_array('dawn',b''.join(patterns))
    home_array('vista',indices)
