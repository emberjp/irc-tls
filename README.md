# IRC sobre TLS (Implementação Mínima)

Um servidor e cliente IRC mínimos escritos em Python, com criptografia TLS para comunicação segura.

Este projeto foi desenvolvido como trabalho prático de uma disciplina de Redes de Computadores na graduação.

## Funcionalidades

- Servidor IRC baseado em TCP com suporte a múltiplos clientes concorrentes (uma thread por cliente)
- Criptografia TLS usando certificados autoassinados
- Comandos IRC essenciais: `NICK`, `USER`, `JOIN`, `PART`, `NAMES`, `PRIVMSG`, `QUIT`, `PING`/`PONG`
- Suporte a canais com broadcast de mensagens
- Respostas numéricas essenciais do IRC (001, 353, 366, 401, 412, 421, 431, 433, 461, 462)
- Parsing de linhas com framing `\r\n` (trata leituras parciais)
- Limite de tamanho de linha (RFC 2812: 512 bytes incluindo CRLF)

## Requisitos

- Python 3.8+
- OpenSSL (para geração do certificado)
- Linux, macOS ou Windows (testado no Linux)

## Configuração

### 1. Gerar um certificado autoassinado

Execute uma vez no diretório do projeto:

```bash
openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/CN=localhost"
```

Isso cria cert.pem (certificado público) e key.pem (chave privada).

Não faça commit desses arquivos no Git.

### 2. Executar o servidor

```bash
python server.py
```

O servidor escuta em 0.0.0.0:6697.

### 3. Executar os clientes

Em terminais separados:

```bash
python client.py alice
python client.py bob
```

## Comandos do Cliente

Após conectar, use os seguintes comandos:

| Comando | Descrição |
| --- | --- |
| `/join #canal` | Entrar em um canal |
| `/part #canal` | Sair de um canal |
| `/names #canal` | Listar usuários ativos em um canal |
| `/msg <alvo> <texto>` | Enviar mensagem para um usuário (bob) ou canal (#teste) |
| `/nick <novo_nick>` | Alterar nickname |
| `/quit` | Desconectar |

Exemplo de sessão:

```text
> /join #teste
> /names #teste
> /msg #teste olá pessoal
> /msg bob mensagem direta
```

## Estrutura do Projeto

```text
.
├── server.py       # Servidor IRC (TLS)
├── client.py       # Cliente IRC (TLS)
├── README.md       # Este documento
├── .gitignore      # Exclui arquivos *.pem
└── cert.pem        # Gerado (não commitado)
└── key.pem         # Gerado (não commitado)
```

## Licença

Este projeto é para fins acadêmicos. Use e modifique livremente.