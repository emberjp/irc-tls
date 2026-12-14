# IRC over TLS (Minimal Implementation)

A minimal IRC server and client written in Python, with TLS encryption for secure communication.
This project was developed as a practical assignment for an undergraduate Computer Networks course.

## Features

- TCP-based IRC server supporting multiple concurrent clients (one thread per client)
- TLS encryption using self-signed certificates
- Core IRC commands: `NICK`, `USER`, `JOIN`, `PART`, `PRIVMSG`, `QUIT`, `PING`/`PONG`
- Channel support with broadcast messaging
- Essential IRC numeric replies (001, 353, 366, 401, 412, 421, 431, 433, 461, 462)
- Robust line parsing with `\r\n` framing (handles partial reads)
- Line length limit enforcement (RFC 2812: 512 bytes including CRLF)

## Requirements

- Python 3.8+
- OpenSSL (for certificate generation)
- Linux, macOS, or Windows (tested on Linux)

## Setup

### 1. Generate a self-signed certificate

Run once in the project directory:

```bash
openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/CN=localhost"
```

This creates cert.pem (public certificate) and key.pem (private key).
Never commit these files to Git.

### 2. Run the Server

```bash
python server.py
```

The server listens on 0.0.0.0:6697.

### 3. Run the Cliend

```bash
python server.py <name>
```

