#!/usr/bin/env python3
"""WebSocket protocol: framing, handshake, ping/pong, fragmentation."""
import sys, hashlib, base64, struct, os

MAGIC = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

class WebSocketFrame:
    def __init__(self, opcode, payload, fin=True, masked=False):
        self.opcode, self.payload = opcode, payload
        self.fin, self.masked = fin, masked
    def encode(self):
        frame = bytearray()
        byte1 = (0x80 if self.fin else 0) | self.opcode
        frame.append(byte1)
        length = len(self.payload)
        mask_bit = 0x80 if self.masked else 0
        if length < 126: frame.append(mask_bit | length)
        elif length < 65536:
            frame.append(mask_bit | 126); frame.extend(struct.pack(">H", length))
        else:
            frame.append(mask_bit | 127); frame.extend(struct.pack(">Q", length))
        if self.masked:
            mask = os.urandom(4); frame.extend(mask)
            frame.extend(bytes(b ^ mask[i%4] for i,b in enumerate(self.payload)))
        else: frame.extend(self.payload)
        return bytes(frame)

class WebSocketConnection:
    TEXT, BINARY, CLOSE, PING, PONG = 0x1, 0x2, 0x8, 0x9, 0xA
    def __init__(self, is_server=False):
        self.is_server = is_server; self.state = "CONNECTING"
        self.messages = []; self.fragments = []
    def accept_handshake(self, key):
        accept = base64.b64encode(hashlib.sha1((key+MAGIC).encode()).digest()).decode()
        self.state = "OPEN"; return accept
    def send(self, data, binary=False):
        opcode = self.BINARY if binary else self.TEXT
        payload = data if isinstance(data, bytes) else data.encode()
        return WebSocketFrame(opcode, payload, masked=not self.is_server)
    def ping(self): return WebSocketFrame(self.PING, b"ping")
    def pong(self, data=b"ping"): return WebSocketFrame(self.PONG, data)
    def close(self, code=1000, reason=""):
        payload = struct.pack(">H", code) + reason.encode()
        self.state = "CLOSING"; return WebSocketFrame(self.CLOSE, payload)

def main():
    client, server = WebSocketConnection(), WebSocketConnection(True)
    key = base64.b64encode(os.urandom(16)).decode()
    accept = server.accept_handshake(key)
    print(f"  Handshake: key={key[:16]}..., accept={accept[:16]}...")
    msg = client.send("Hello, WebSocket!")
    frame = msg.encode()
    print(f"  Text frame: {len(frame)} bytes, opcode={msg.opcode}")
    ping = server.ping(); pong = client.pong()
    print(f"  Ping frame: {len(ping.encode())} bytes")
    close = client.close(1000, "bye")
    print(f"  Close frame: code=1000, {len(close.encode())} bytes")

if __name__ == "__main__": main()
