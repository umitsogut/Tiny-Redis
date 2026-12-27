
import socket
import threading
import time

database = {}
subscribers = {}
lock = threading.Lock()
stop_event = threading.Event()


def read_command(data):
    try:
        if not data.startswith(b"*"):
            return None, 0

        end = data.find(b"\r\n")
        if end == -1:
            return None, -1

        count = int(data[1:end])
        if count < 1:
            return None, 0

        pos = end + 2
        args = []

        for _ in range(count):
            if data[pos:pos + 1] != b"$":
                return None, 0

            end = data.find(b"\r\n", pos)
            if end == -1:
                return None, -1

            length = int(data[pos + 1:end])
            if length < 0:
                return None, 0

            pos = end + 2

            if len(data) < pos + length + 2:
                return None, -1

            args.append(data[pos:pos + length])
            pos += length

            if data[pos:pos + 2] != b"\r\n":
                return None, 0

            pos += 2

        return args, pos

    except (ValueError, IndexError):
        return None, 0


def handle_client(conn):
    buffer = b""
    client_channels = set()

    try:
        while not stop_event.is_set():
            data = conn.recv(4096)

            if not data:
                break

            buffer += data

            while buffer:
                args, consumed = read_command(buffer)

                if consumed == -1:
                    break

                if args is None:
                    conn.sendall(b"-Parsing error!\r\n")
                    buffer = b""
                    break

                buffer = buffer[consumed:]
                command = args[0].upper()

                if command == b"PING" and len(args) == 1:
                    conn.sendall(b"+PONG\r\n")

                elif command == b"ECHO" and len(args) == 2:
                    message = args[1]
                    conn.sendall(
                        b"$" + str(len(message)).encode()
                        + b"\r\n" + message + b"\r\n"
                    )

                elif command == b"SET":
                    if len(args) == 3:
                        with lock:
                            database[args[1]] = (args[2], None)
                        conn.sendall(b"+OK\r\n")

                    elif len(args) == 5 and args[3].upper() == b"EX":
                        try:
                            seconds = int(args[4])

                            if seconds < 0:
                                conn.sendall(b"-Parsing error!\r\n")
                            else:
                                with lock:
                                    database[args[1]] = (
                                        args[2], time.time() + seconds
                                    )
                                conn.sendall(b"+OK\r\n")

                        except ValueError:
                            conn.sendall(b"-Parsing error!\r\n")

                    else:
                        conn.sendall(b"-Parsing error!\r\n")

                elif command == b"GET" and len(args) == 2:
                    with lock:
                        item = database.get(args[1])

                        if item is not None:
                            value, expiry = item

                            if expiry is not None and time.time() >= expiry:
                                del database[args[1]]
                                value = None
                        else:
                            value = None

                    if value is None:
                        conn.sendall(b"$-1\r\n")
                    else:
                        conn.sendall(
                            b"$" + str(len(value)).encode()
                            + b"\r\n" + value + b"\r\n"
                        )

                elif command == b"DEL" and len(args) == 2:
                    with lock:
                        database.pop(args[1], None)
                    conn.sendall(b"+OK\r\n")

                elif command == b"SUBSCRIBE" and len(args) >= 2:
                    with lock:
                        for channel in args[1:]:
                            if channel not in subscribers:
                                subscribers[channel] = set()

                            subscribers[channel].add(conn)
                            client_channels.add(channel)

                    conn.sendall(b"+OK\r\n")

                elif command == b"PUBLISH" and len(args) == 3:
                    channel = args[1]
                    message = args[2]

                    response = (
                        b"*3\r\n"
                        b"$7\r\nmessage\r\n"
                        + b"$" + str(len(channel)).encode()
                        + b"\r\n" + channel + b"\r\n"
                        + b"$" + str(len(message)).encode()
                        + b"\r\n" + message + b"\r\n"
                    )

                    with lock:
                        clients = list(subscribers.get(channel, set()))

                    count = 0

                    for client in clients:
                        try:
                            client.sendall(response)
                            count += 1
                        except OSError:
                            pass

                    conn.sendall(
                        b":" + str(count).encode() + b"\r\n"
                    )

                elif command == b"EXIT" and len(args) == 1:
                    stop_event.set()
                    return

                elif command in (
                    b"PING", b"ECHO", b"GET", b"DEL",
                    b"EXIT", b"SUBSCRIBE", b"PUBLISH"
                ):
                    conn.sendall(b"-Parsing error!\r\n")

                else:
                    conn.sendall(b"-Unknown command!\r\n")

    except OSError:
        pass

    finally:
        with lock:
            for channel in client_channels:
                if channel in subscribers:
                    subscribers[channel].discard(conn)

                    if not subscribers[channel]:
                        del subscribers[channel]

        conn.close()


server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", 6379))
server.listen(5)
server.settimeout(0.5)

try:
    while not stop_event.is_set():
        try:
            conn, addr = server.accept()
        except socket.timeout:
            continue

        thread = threading.Thread(
            target=handle_client,
            args=(conn,),
            daemon=True
        )
        thread.start()

finally:
    server.close()
