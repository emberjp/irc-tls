#!/usr/bin/env python3
"""Servidor IRC mínimo sobre TLS."""
import socket
import ssl
import threading
import logging

HOST, PORT = "0.0.0.0", 6697
CERTFILE, KEYFILE = "cert.pem", "key.pem"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# Estado global protegido por lock
lock = threading.Lock()
clients = {}          # nick -> Client
channels = {}         # canal -> set(nick)


class Client:
    def __init__(self, conn, addr):
        self.conn = conn
        self.addr = addr
        self.nick = None
        self.user = None
        self.buf = b""
        self.alive = True

    def send(self, line: str):
        try:
            self.conn.sendall((line + "\r\n").encode("utf-8"))
        except OSError:
            self.alive = False

    def send_numeric(self, code: str, text: str):
        target = self.nick or "*"
        self.send(f":server {code} {target} :{text}")


def broadcast(channel: str, line: str, exclude_nick=None):
    for nick in list(channels.get(channel, ())):
        if nick == exclude_nick:
            continue
        c = clients.get(nick)
        if c:
            c.send(line)


def handle_line(client: Client, line: str):
    logging.info("<- %s: %s", client.nick or client.addr, line)
    parts = line.split(" ")
    cmd = parts[0].upper()
    args = parts[1:]

    if cmd == "NICK":
        if not args:
            client.send_numeric("431", "Nenhum apelido (nick) fornecido")
            return
        new = args[0]
        with lock:
            if new in clients:
                client.send_numeric("433", f"{new} :Apelido ja esta em uso")
                return
            old = client.nick
            if old:
                del clients[old]
                for ch, members in channels.items():
                    if old in members:
                        members.discard(old)
                        broadcast(ch, f":{old}!{old}@local NICK :{new}")
                        members.add(new)
                client.send(f":{old}!{old}@local NICK :{new}")
            client.nick = new
            clients[new] = client

        # Se já possuía um apelido anterior, encerra aqui (não reenvia o 001)
        if old:
            return

        if not client.user:
            # aguarda comando USER na conexão inicial
            return
        client.send_numeric("001", f"Bem-vindo ao servidor IRC, {new}!")

    elif cmd == "USER":
        if client.nick and client.user:
            client.send_numeric("462", "Voce nao pode se registrar novamente")
            return
        client.user = args[0] if args else "user"
        if client.nick:
            client.send_numeric("001", f"Bem-vindo ao servidor IRC, {client.nick}!")

    elif cmd == "PING":
        client.send(f":server PONG server :{' '.join(args)}")

    elif cmd == "JOIN":
        if not client.nick:
            client.send_numeric("451", "Voce ainda nao se registrou (use NICK e USER)")
            return
        if not args:
            client.send_numeric("461", "JOIN :Parametros insuficientes")
            return
        ch = args[0]
        with lock:
            members = channels.setdefault(ch, set())
            members.add(client.nick)
        client.send(f":{client.nick}!{client.nick}@local JOIN {ch}")
        # 353 (LISTA DE NOMES) + 366 (FIM DA LISTA)
        names = " ".join(sorted(channels[ch]))
        client.send_numeric("353", f"= {ch} :{names}")
        client.send_numeric("366", f"{ch} :Fim da lista de membros")
        broadcast(ch, f":{client.nick}!{client.nick}@local JOIN {ch}", exclude_nick=client.nick)

    elif cmd == "PART":
        if not args:
            client.send_numeric("461", "PART :Parametros insuficientes")
            return
        ch = args[0]
        with lock:
            if ch in channels:
                channels[ch].discard(client.nick)
                if not channels[ch]:
                    del channels[ch]
        broadcast(ch, f":{client.nick}!{client.nick}@local PART {ch}")

    elif cmd == "NAMES":
        if not args:
            client.send_numeric("461", "NAMES :Informe o canal (Ex: /names #sala)")
            return
        ch = args[0]
        with lock:
            if ch in channels:
                names = " ".join(sorted(channels[ch]))
                client.send_numeric("353", f"= {ch} :Lista de pessoas ativas na sala {ch}: {names}")
            else:
                client.send_numeric("353", f"= {ch} :Lista de pessoas ativas na sala {ch}: (sala vazia ou inexistente)")
            client.send_numeric("366", f"{ch} :Fim da lista de pessoas ativas")

    elif cmd == "PRIVMSG":
        # formato: PRIVMSG <target> :<texto>
        if ":" not in line:
            client.send_numeric("412", "Nenhum texto para enviar")
            return
        target = args[0]
        text = line.split(":", 1)[1]
        if target.startswith("#"):
            broadcast(target, f":{client.nick}!{client.nick}@local PRIVMSG {target} :{text}")
        else:
            dest = clients.get(target)
            if dest:
                dest.send(f":{client.nick}!{client.nick}@local PRIVMSG {target} :{text}")
            else:
                client.send_numeric("401", f"{target} :Usuario nao encontrado")

    elif cmd == "QUIT":
        raise ConnectionAbortedError("QUIT")

    else:
        client.send_numeric("421", f"{cmd} :Comando desconhecido")


def client_thread(conn, addr):
    client = Client(conn, addr)
    try:
        while client.alive:
            data = conn.recv(4096)
            if not data:
                break
            client.buf += data
            while b"\r\n" in client.buf:
                raw, client.buf = client.buf.split(b"\r\n", 1)
                if len(raw) > 510:  # IRC: linha <= 512 incl. CRLF
                    client.send_numeric("400", "Linha muito longa (limite de 512 bytes)")
                    continue
                try:
                    handle_line(client, raw.decode("utf-8", errors="replace"))
                except ConnectionAbortedError:
                    raise
    except (ConnectionResetError, ConnectionAbortedError):
        pass
    finally:
        with lock:
            if client.nick and clients.get(client.nick) is client:
                del clients[client.nick]
            for ch in list(channels):
                if client.nick in channels[ch]:
                    channels[ch].discard(client.nick)
                    broadcast(ch, f":{client.nick}!{client.nick}@local QUIT :Saiu do chat")
                    if not channels[ch]:
                        del channels[ch]
        try:
            conn.close()
        except OSError:
            pass
        logging.info("Desconectado %s", addr)


def main():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(certfile=CERTFILE, keyfile=KEYFILE)

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(50)
    logging.info("Servidor IRC+TLS ouvindo em %s:%d", HOST, PORT)

    while True:
        raw_conn, addr = srv.accept()
        try:
            tls_conn = ctx.wrap_socket(raw_conn, server_side=True)
        except ssl.SSLError as e:
            logging.warning("Falha no handshake TLS de %s: %s", addr, e)
            raw_conn.close()
            continue
        threading.Thread(target=client_thread, args=(tls_conn, addr), daemon=True).start()


if __name__ == "__main__":
    main()