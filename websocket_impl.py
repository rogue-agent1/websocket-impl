#!/usr/bin/env python3
"""WebSocket frame parser/builder."""
import struct,hashlib,base64,os
MAGIC="258EAFA5-E914-47DA-95CA-5AB15C0F3583"
def accept_key(key): return base64.b64encode(hashlib.sha1((key+MAGIC).encode()).digest()).decode()
def build_frame(payload,opcode=1,mask=True):
    if isinstance(payload,str): payload=payload.encode()
    frame=bytes([0x80|opcode])
    length=len(payload)
    if length<126: frame+=bytes([(0x80 if mask else 0)|length])
    elif length<65536: frame+=bytes([(0x80 if mask else 0)|126])+struct.pack(">H",length)
    else: frame+=bytes([(0x80 if mask else 0)|127])+struct.pack(">Q",length)
    if mask:
        mask_key=os.urandom(4);frame+=mask_key
        payload=bytes(b^mask_key[i%4] for i,b in enumerate(payload))
    return frame+payload
def parse_frame(data):
    i=0;fin=bool(data[i]&0x80);opcode=data[i]&0x0f;i+=1
    masked=bool(data[i]&0x80);length=data[i]&0x7f;i+=1
    if length==126: length=struct.unpack(">H",data[i:i+2])[0];i+=2
    elif length==127: length=struct.unpack(">Q",data[i:i+8])[0];i+=8
    mask_key=None
    if masked: mask_key=data[i:i+4];i+=4
    payload=data[i:i+length]
    if mask_key: payload=bytes(b^mask_key[j%4] for j,b in enumerate(payload))
    return {"fin":fin,"opcode":opcode,"payload":payload,"length":length}
OPCODES={0:"continuation",1:"text",2:"binary",8:"close",9:"ping",10:"pong"}
if __name__=="__main__":
    key=base64.b64encode(os.urandom(16)).decode()
    ak=accept_key(key);print(f"Accept key: {ak}")
    frame=build_frame("Hello WebSocket!")
    parsed=parse_frame(frame)
    assert parsed["payload"]==b"Hello WebSocket!"
    print(f"Frame: opcode={parsed['opcode']}, len={parsed['length']}, payload={parsed['payload'].decode()}")
    print("WebSocket OK")
