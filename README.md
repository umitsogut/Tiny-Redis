# Tiny Redis

A lightweight, in-memory database server implemented in Python. 
This project recreates some of the core functionality of Redis using TCP sockets and the Redis Serialization Protocol (RESP).

## Features

- **TCP Server:** Listens for client connections on port `6379`.
- **PING:** Checks whether the server is running.
- **ECHO:** Returns a message sent by the client.
- **SET:** Stores key-value pairs in memory.
- **GET:** Retrieves values using their keys.
- **DEL:** Deletes stored keys.
- **Key Expiration:** Automatically expires keys after a specified number of seconds.
- **Multiple Connections:** Supports simultaneous clients using Python threading.
- **Publish/Subscribe:** Allows clients to subscribe to channels and receive published messages.

## Technologies Used

- Python 3
- Socket Programming
- TCP/IP
- Threading
- Redis Serialization Protocol (RESP)
- In-memory data storage using Python dictionaries

## Getting Started

### Run the Server

The server listens on:

```text
0.0.0.0:6379
```

## Supported Commands

| Command | Description |
|---|---|
| `PING` | Returns PONG |
| `ECHO message` | Returns the supplied message |
| `SET key value` | Stores a key-value pair |
| `SET key value EX seconds` | Stores a value with expiration |
| `GET key` | Retrieves a stored value |
| `DEL key` | Deletes a key |
| `SUBSCRIBE channel` | Subscribes to a channel |
| `PUBLISH channel message` | Publishes a message to subscribers |
| `EXIT` | Shuts down the server |

## Example Commands

Commands use the Redis Serialization Protocol (RESP).

**PING**

```text
*1\r\n$4\r\nPING\r\n
```

Response:

```text
+PONG\r\n
```

**SET and GET**

```text
SET name Layla
```

Response:

```text
+OK
```

```text
GET name
```

Response:

```text
$5\r\nLayla\r\n
```

**Key Expiration**

```text
SET name Layla EX 60
```

Stores the value for 60 seconds.

**Publish/Subscribe**

Client 1:

```text
SUBSCRIBE anime-news
```

Client 2:

```text
PUBLISH anime-news Hello!
```

Client 1 receives the published message.
