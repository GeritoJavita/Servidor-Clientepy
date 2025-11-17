import socket
import threading
import json
import os

HOST = "127.0.0.1"
PORT = 5000

events = {}  # { event_name: set(client_sockets) }
clients = set()

lock = threading.Lock()

def broadcast(event_name, message):
    """Envía mensaje a todos los suscritos a un evento."""
    with lock:
        if event_name in events:
            to_remove = []
            for client in events[event_name]:
                try:
                    client.sendall(message.encode())
                except:
                    to_remove.append(client)

            # Purga clientes muertos
            for dead in to_remove:
                for e in events:
                    events[e].discard(dead)
                clients.discard(dead)


def purge_disconnected(client_socket):
    """Elimina un cliente de todas las suscripciones."""
    with lock:
        for ev in events:
            events[ev].discard(client_socket)
        clients.discard(client_socket)


def handle_client(client_socket):
    clients.add(client_socket)

    while True:
        try:
            data = client_socket.recv(1024).decode()
            if not data:
                break

            print(f"[CLIENTE] {data}")

            parts = data.split()
            cmd = parts[0]

            if cmd == "sub":
                event = parts[1]
                with lock:
                    if event not in events:
                        events[event] = set()
                    events[event].add(client_socket)

            elif cmd == "unsub":
                event = parts[1]
                with lock:
                    if event in events:
                        events[event].discard(client_socket)

            elif cmd == "ask":
                client_socket.sendall(("EVENTS " + json.dumps(list(events.keys()))).encode())

        except:
            break

    purge_disconnected(client_socket)
    client_socket.close()


def save_events(filename):
    data = {"events": list(events.keys())}
    with open(filename, "w") as f:
        json.dump(data, f)
    print("Eventos guardados.")


def load_events(filename):
    if os.path.exists(filename):
        with open(filename, "r") as f:
            data = json.load(f)
            for ev in data["events"]:
                if ev not in events:
                    events[ev] = set()
        print("Eventos cargados.")


def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen()

    print(f"Servidor escuchando en {HOST}:{PORT}")

    # Thread que escucha clientes
    def accept_clients():
        while True:
            client_socket, addr = server.accept()
            print(f"[NUEVO CLIENTE] {addr}")
            threading.Thread(target=handle_client, args=(client_socket,), daemon=True).start()

    threading.Thread(target=accept_clients, daemon=True).start()

    # Bucle de comandos del servidor
    while True:
        cmd = input(">> ")

        if cmd == "exit":
            broadcast("exit", "SERVER_EXIT")
            print("Cerrando servidor...")
            server.close()
            break

        elif cmd.startswith("add "):
            ev = cmd.split()[1]
            with lock:
                if ev not in events:
                    events[ev] = set()
            print(f"Evento {ev} añadido.")

        elif cmd.startswith("remove "):
            ev = cmd.split()[1]
            with lock:
                if ev in events:
                    del events[ev]
            print(f"Evento {ev} eliminado.")

        elif cmd.startswith("trigger "):
            ev = cmd.split()[1]
            broadcast(ev, f"EVENT_TRIGGER {ev}")
            print(f"Evento {ev} publicado.")

        elif cmd.startswith("list "):
            ev = cmd.split()[1]
            if ev in events:
                print(f"{ev}: {len(events[ev])} suscritos")
            else:
                print("Evento no existe.")

        elif cmd == "all":
            for ev in events:
                print(f"{ev}: {len(events[ev])} suscriptores")

        elif cmd.startswith("save "):
            save_events(cmd.split()[1])

        elif cmd.startswith("load "):
            load_events(cmd.split()[1])


if __name__ == "__main__":
    start_server()
