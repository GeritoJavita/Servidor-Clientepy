import socket
import threading
import json
import os

HOST = "127.0.0.1"
PORT = 5000

subscriptions = set()

def listen_server(sock):
    while True:
        try:
            msg = sock.recv(1024).decode()
            if not msg:
                break

            print("\n[NOTIFICACIÓN] ", msg)

            if msg.startswith("EVENT_TRIGGER"):
                _, event = msg.split()
                print(f"Evento recibido: {event}")

            if msg.startswith("SERVER_EXIT"):
                print("El servidor se apagó.")
                os._exit(0)

        except:
            break


def save_local(filename):
    data = {"subs": list(subscriptions)}
    with open(filename, "w") as f:
        json.dump(data, f)
    print("Suscripciones guardadas.")


def load_local(filename):
    if os.path.exists(filename):
        with open(filename, "r") as f:
            data = json.load(f)
        subscriptions.clear()
        subscriptions.update(data["subs"])
        print("Suscripciones cargadas.")


def start_client():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((HOST, PORT))

    threading.Thread(target=listen_server, args=(sock,), daemon=True).start()

    while True:
        cmd = input(">> ")

        if cmd.startswith("sub "):
            ev = cmd.split()[1]
            subscriptions.add(ev)
            sock.sendall(cmd.encode())

        elif cmd.startswith("unsub "):
            ev = cmd.split()[1]
            subscriptions.discard(ev)
            sock.sendall(cmd.encode())

        elif cmd == "list":
            print("Suscrito a:", subscriptions)

        elif cmd == "ask":
            sock.sendall("ask".encode())

        elif cmd.startswith("save "):
            save_local(cmd.split()[1])

        elif cmd.startswith("load "):
            load_local(cmd.split()[1])


if __name__ == "__main__":
    start_client()
