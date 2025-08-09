import os, socket, hashlib

SERVER_HOST = "host.docker.internal"  # reach the host machine from container
SERVER_PORT = 9000
DATA_DIR = "/clientdata"
os.makedirs(DATA_DIR, exist_ok=True)

def recv_until_blank_line(sock):
    data = b""
    while b"\n\n" not in data:
        chunk = sock.recv(1024)
        if not chunk:
            break
        data += chunk
    header, rest = data.split(b"\n\n", 1)
    return header.decode("utf-8", "replace"), rest

def parse_header(header_text):
    # Very simple header parser: "KEY: value" per line
    meta = {}
    for line in header_text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().upper()] = v.strip()
    return meta

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    print(f"[client] connecting to {SERVER_HOST}:{SERVER_PORT} ...")
    s.connect((SERVER_HOST, SERVER_PORT))

    header_text, leftover = recv_until_blank_line(s)
    meta = parse_header(header_text)

    fname = meta.get("FILENAME", "received.bin")
    size = int(meta.get("SIZE", "0"))
    checksum_remote = meta.get("CHECKSUM", "")

    print(f"[client] header: file={fname} size={size} checksum={checksum_remote}")

    # We may already have some of the file bytes (leftover)
    content = bytearray(leftover)
    while len(content) < size:
        chunk = s.recv(min(4096, size - len(content)))
        if not chunk:
            break
        content.extend(chunk)

    # Save file
    out_path = os.path.join(DATA_DIR, fname)
    with open(out_path, "wb") as f:
        f.write(content)

    # Verify checksum
    checksum_local = hashlib.md5(content).hexdigest()
    if checksum_local == checksum_remote:
        print("[client] ✅ Integrity verified — checksums match.")
    else:
        print("[client] ❌ Checksum mismatch!")
        print(f"[client] local={checksum_local} remote={checksum_remote}")

    print(f"[client] saved to {out_path}")

