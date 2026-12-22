"""Send commands to the local test server over RCON: python tools/rcon.py "cmd1" "cmd2" ..."""
import socket, struct, sys
from pathlib import Path

pw = (Path(__file__).resolve().parent.parent / "server" / ".rcon").read_text().strip()

def packet(s, rid, kind, body):
    data = struct.pack("<ii", rid, kind) + body.encode() + b"\x00\x00"
    s.sendall(struct.pack("<i", len(data)) + data)
    n = struct.unpack("<i", s.recv(4))[0]
    buf = b""
    while len(buf) < n:
        buf += s.recv(n - len(buf))
    return buf[8:-2].decode(errors="replace")

with socket.create_connection(("127.0.0.1", 25575), timeout=30) as s:
    packet(s, 1, 3, pw)
    for c in sys.argv[1:]:
        print(f"> {c}\n{packet(s, 2, 2, c)}")
