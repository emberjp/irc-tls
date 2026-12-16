#!/usr/bin/env python3
"""Cliente IRC mínimo sobre TLS."""
import socket
import ssl
import threading
import sys

HOST, PORT = "localhost", 6697
NICK = sys.argv[1] if len(sys.argv) > 1 else "user1"


def recv_loop(sock):
    buf = b""
    while True:
        try:
            data = sock.recv(4096)
        except OSError:
            break
        if not data:
            break
        buf += data
        while b"\r\n" in buf:
            raw, buf = buf.split(b"\r\n", 1)
            line = raw.decode("utf-8", errors="replace")
            print(f"\r{line}\n> ", end="", flush=True)


def main():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # certificado autoassinado

    raw = socket.create_connection((HOST, PORT))
    sock = ctx.wrap_socket(raw, server_hostname=HOST)

    sock.sendall(f"NICK {NICK}\r\n".encode())
    sock.sendall(f"USER {NICK} 0 * :{NICK}\r\n".encode())

    threading.Thread(target=recv_loop, args=(sock,), daemon=True).start()

    print("Comandos disponiveis: /join #canal  /part #canal  /names #canal  /msg target text  /quit")
    try:
        while True:
            line = input("> ").strip()
            if not line:
                continue
            if line.startswith("/"):
                cmd, _, rest = line[1:].partition(" ")
                cmd = cmd.upper()
                if cmd == "JOIN":
                    sock.sendall(f"JOIN {rest}\r\n".encode())
                elif cmd == "PART":
                    sock.sendall(f"PART {rest}\r\n".encode())
                elif cmd == "MSG":
                    target, _, text = rest.partition(" ")
                    sock.sendall(f"PRIVMSG {target} :{text}\r\n".encode())
                elif cmd == "QUIT":
                    sock.sendall(b"QUIT\r\n")
                    break
                elif cmd == "NICK":
                    sock.sendall(f"NICK {rest}\r\n".encode())
                elif cmd == "NAMES":
                    sock.sendall(f"NAMES {rest}\r\n".encode())
                else:
                    print("Comando desconhecido")
            else:
                print("Use /msg <alvo> <texto> (ou /join para entrar em um canal e depois /msg #canal ...)")
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        sock.close()


if __name__ == "__main__":
    main()
