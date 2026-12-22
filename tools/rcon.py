"""Send commands to the local test server over RCON: python tools/rcon.py "cmd1" "cmd2" ..."""
import os, socket, struct, sys
from pathlib import Path

# FROST_SERVER=server2 targets the second test server (its own RCON port in server.properties).
server_dir = Path(__file__).resolve().parent.parent / os.environ.get("FROST_SERVER", "server")
pw = (server_dir / ".rcon").read_text().strip()
port = 25575
for line in (server_dir / "server.properties").read_text().splitlines():
    if line.startswith("rcon.port="):
        port = int(line.split("=", 1)[1])

def packet(s, rid, kind, body):
    data = struct.pack("<ii", rid, kind) + body.encode() + b"\x00\x00"
    s.sendall(struct.pack("<i", len(data)) + data)
    n = struct.unpack("<i", s.recv(4))[0]
    buf = b""
    while len(buf) < n:
        buf += s.recv(n - len(buf))
    return buf[8:-2].decode(errors="replace")

with socket.create_connection(("127.0.0.1", port), timeout=30) as s:
    packet(s, 1, 3, pw)
    for c in sys.argv[1:]:
        print(f"> {c}\n{packet(s, 2, 2, c)}")
