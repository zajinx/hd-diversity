def dec(b):
    if b[:4]!=b'FLS1': return b
    k=b'Gene'; return bytes(c^(((k[i%4]+i)&0xff)|0x80) for i,c in enumerate(b[4:]))
def crc(s):  # CreateID
    poly=0xA001<<14; t=[]
    for i in range(256):
        x=i
        for _ in range(8): x=(x>>1)^poly if x&1 else x>>1
        t.append(x&0xffffffff)
    h=0
    for c in s.lower().encode(): h=(h>>8)^t[(h&0xff)^c]
    h=((h>>24)|((h>>8)&0xff00)|((h<<8)&0xff0000)|((h<<24)&0xffffffff))
    return (h>>2)|0x80000000
