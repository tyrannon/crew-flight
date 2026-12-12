"""Decode the linked title and compare every pixel with the source PNG."""
import re
from pathlib import Path
from crew import png

rom=Path('build/flight.gbc').read_bytes()
def data(name,bank,kind='title_map',size=1):
    header=Path('build/'+kind+'.h').read_text()
    match=re.search(r'\b'+name+r'\[\]=\{([^}]+)',header)
    if not match:
        assert name=='extra_pixels'
        return b''
    raw=b''.join(int(n).to_bytes(size,'little') for n in match[1].split(','))
    offset=rom.index(raw,bank*16384,(bank+1)*16384)
    return rom[offset:offset+len(raw)]

pixels=[data('extra_pixels',2),data('pixels',3,'title_pixels')]
tiles=data('title_map',2)
attrs=data('title_attr',2)
pal=data('title_pal',2,size=2)
assert len(tiles)==len(attrs)==360 and len(pal)<=64
assert len(pixels[0])<=160*16 and len(pixels[1])<=256*16
for y,row in enumerate(png('art/title.png')):
    for x,(r,g,b,a) in enumerate(row):
        i=y//8*20+x//8
        attr=attrs[i]
        pos=tiles[i]*16+2*(y%8)
        lo,hi=pixels[attr>>3][pos:pos+2]
        bit=7-x%8
        colour=((lo>>bit)&1)+2*((hi>>bit)&1)
        j=8*(attr&7)+2*colour
        assert pal[j]+256*pal[j+1]==(r>>3)+32*(g>>3)+1024*(b>>3) and a==255,(x,y)
print('Title ROM round trip OK',sum(map(len,pixels))//16,'patterns',len(pal)//8,'palettes')
