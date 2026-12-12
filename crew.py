import struct
import zlib

def png(path):
    with open(path,'rb') as f:
        assert f.read(8)==b'\x89PNG\r\n\x1a\n'
        data=b''
        while True:
            n,tag=struct.unpack('>I4s',f.read(8))
            block=f.read(n)
            f.read(4)
            if tag==b'IHDR':
                w,h,*fmt=struct.unpack('>II5B',block)
                assert fmt==[8,6,0,0,0]
            if tag==b'IDAT': data+=block
            if tag==b'IEND': break
    stream=iter(zlib.decompress(data))
    prev=[0]*(4*w)
    rows=[]
    for _ in range(h):
        mode=next(stream)
        line=[]
        for i in range(4*w):
            a,b,c=line[i-4] if i>=4 else 0,prev[i],prev[i-4] if i>=4 else 0
            p=a+b-c
            pred=min((a,b,c),key=lambda x:abs(p-x))
            line.append((next(stream)+(0,a,b,(a+b)//2,pred)[mode])&255)
        rows.append([tuple(line[i:i+4]) for i in range(0,len(line),4)])
        prev=line
    return rows

def cell(rows,x,y,h):
    return [r[x*24:x*24+24] for r in rows[y*h:y*h+h]]

def frames(face):
    rows=png('art/'+('faces' if face else 'ships')+'.png')
    for i in range(15 if face else 14):
        yield [cell(rows,i%5,2*(i//5)+j,24) for j in range(2)] if face else [cell(rows,j,i,16) for j in range(3)]
