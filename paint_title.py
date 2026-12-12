"""Optional original title artwork source. Build consumes only the finished PNG."""
from PIL import Image, ImageDraw
from random import Random
from glyphs import letters

def rgb(r,g,b):
    return tuple(round(v*255/31) for v in (r,g,b))+(255,)
sky=rgb(2,2,7)
white=rgb(31,31,31)
aqua=rgb(11,29,31)
violet=rgb(11,9,24)
gold=rgb(31,26,9)
im=Image.new('RGBA',(160,144),sky)
d=ImageDraw.Draw(im)
rng=Random(92)
for _ in range(108):
    x,y=rng.randrange(160),rng.randrange(102)
    if 8<=y<79: continue
    d.point((x,y),rng.choice([white,aqua,violet,violet]))
for x,y in [(10,4),(149,4),(31,80),(123,84),(8,80),(92,4),(151,76)]:
    d.line((x-2,y,x+2,y),violet)
    d.line((x,y-3,x,y+3),aqua)
    d.point((x,y),white)
# Chiselled capitals, with the shear applied after drawing.
forms={
'C':(24,[(5,0),(23,0),(23,6),(8,6),(8,15),(23,15),(23,21),(4,21),(0,17),(0,5)]),
'R':(25,[(0,0),(20,0),(24,4),(24,10),(19,14),(24,21),(15,21),(10,14),(7,14),(7,21),(0,21)],[(8,5),(16,5),(16,9),(8,9)]),
'E':(23,[(0,0),(22,0),(22,5),(8,5),(8,8),(19,8),(19,13),(8,13),(8,16),(22,16),(22,21),(0,21)]),
'W':(33,[(0,0),(7,0),(7,14),(12,10),(12,3),(20,3),(20,10),(25,14),(25,0),(32,0),(32,17),(28,21),(21,21),(16,16),(11,21),(4,21),(0,17)]),
'F':(21,[(0,0),(20,0),(20,5),(7,5),(7,9),(17,9),(17,14),(7,14),(7,21),(0,21)]),
'L':(20,[(0,0),(7,0),(7,15),(19,15),(19,21),(0,21)]),
'I':(8,[(0,0),(7,0),(7,21),(0,21)]),
'G':(25,[(5,0),(23,0),(23,5),(8,5),(8,16),(17,16),(17,13),(12,13),(12,9),(24,9),(24,21),(4,21),(0,17),(0,5)]),
'H':(23,[(0,0),(7,0),(7,8),(15,8),(15,0),(22,0),(22,21),(15,21),(15,14),(7,14),(7,21),(0,21)]),
'T':(23,[(0,0),(22,0),(22,6),(15,6),(15,21),(7,21),(7,6),(0,6)])}
for word,y0,top,bottom in [('CREW',12,rgb(21,14,31),rgb(31,11,23)),('FLIGHT',40,rgb(6,28,24),gold)]:
    mask=Image.new('L',im.size)
    m=ImageDraw.Draw(mask)
    x=(163-sum(forms[c][0]+3 for c in word))//2
    for c in word:
        width,*contours=forms[c]
        for i,points in enumerate(contours):
            m.polygon([(x+u,y0+v) for u,v in points],1-i)
        x+=width+3
    for y in range(y0,y0+24):
        shade=rgb(10,5,20) if y<38 else rgb(5,11,20)
        body=top if y<y0+(12 if word=="CREW" else 8) else bottom
        for x in range(160):
            u=x-3+(y-y0)//3
            if not 1<=u<159: continue
            if mask.getpixel((u,y)):
                color=white if not mask.getpixel((u,y-1)) or y in (y0+1,y0+(12 if word=="CREW" else 8)) else body
                if not mask.getpixel((u,y+1)): color=shade
                d.point((x,y),color)
            elif mask.getpixel((u,y-2)) or mask.getpixel((u,y-3)):
                d.point((x,y),shade)
            elif 4<=x<156 and y<65:
                d.point((x,y),sky)
for x,y,w in [(4,19,16),(10,22,10),(1,25,18),(138,18,18),(137,21,12),(136,24,8)]:
    d.line((x,y,x+w,y),white if y==22 else (rgb(21,14,31) if y<24 else rgb(31,11,23)))
def caption(s,y,step,color):
    x=80-(len(s)-1)*step//2-2
    for c in s:
        pattern={'+':'027200','(':'244442',')':'422224'}.get(c)
        if not pattern: pattern=letters[' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'.index(c)]
        for j,row in enumerate(pattern):
            for i in range(4):
                if int(row,16)&(8>>i): d.point((x+i,y+j),color)
        x+=step
d.rectangle((32,68,127,76),sky)
caption('WORKING TITLE',69,7,aqua)
for x in (12,129): d.line((x,72,x+18,72),violet)
# Distant stepped mountains over a vanishing-point runway.
for x in range(160):
    h=max(0,round(max(abs(x-80)-27,0)/6+2*rng.random()))
    d.line((x,105-h,x,106),violet)
d.line((0,106,159,106),aqua)
for i in range(-12,13):
    d.line((80+6*i,107,80+42*i,131),violet)
for y in (109,114,123): d.line((0,y,159,y),violet)
d.rectangle((31,117,128,130),sky)
caption('PRESS START',121,8,gold)
caption('(C) 2026 KAIYA + KITTYLAND CREW',136,5,aqua)
im.save('art/title.png')
im.resize((640,576),0).save('build/preview.png')
