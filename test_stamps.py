"""After build.sh, compare all bank 3 masks to an independent integer line formula."""
import struct
rom=open('build/flight.gbc','rb').read()
sym={n:int(v,16) for k,n,v in (l.split() for l in open('build/flight.noi') if l.startswith('DEF '))}
def pos(n):
    a=sym['_'+n]
    return (a>>16)*16384+(a&16383)
orbit=struct.unpack_from('64b',rom,pos('orbit'))
def verify(i,lines):
    addr=pos('stamps')+struct.unpack_from('<H',rom,pos('offsets')+2*i)[0]
    actual=set()
    want=set()
    for layer in lines:
        while rom[addr]:
            count,page=rom[addr:addr+2]
            addr+=2
            for j in range(count):
                low,mask=rom[addr:addr+2]
                addr+=2
                assert low%2==1
                for bit in range(8):
                    if mask&(128>>bit):actual.add((low//16*8+bit,(page-200)*8+low%16//2))
        addr+=1
        for x,y,u,v in layer:
            if v<y:x,y,u,v=u,v,x,y
            n=max(abs(x-u),v-y)
            for k in range(n+1):
                def dist(a):return (k*abs(a)+(n-1)//2)//n
                want.add((x+(1 if u>x else -1)*dist(u-x),y+dist(v-y)))
        assert actual==want,(i,actual^want)
for t,d in enumerate(orbit):
    x,w=64+d,23+orbit[(t+16)%64]
    for j,s in enumerate([-1,1]):
        u,v=x+s*w,42-s*d
        def diamond(a):return [(u+i*a,v,u,v+k*a) for i in (1,-1) for k in (1,-1)]
        verify(t*3+j,[diamond(7)+[(u-7,v,u+7,v)],[(u,v-7,u,v+7)],diamond(3)])
    verify(t*3+2,[[(x-5,y,x+5,y) for y in (32,52)]+[(x+s*10,42,x+s*5,y) for s in (1,-1) for y in (32,52)],[(x-5,32,x+5,52),(x-5,52,x+5,32)]])
print('512 layer combinations OK')
