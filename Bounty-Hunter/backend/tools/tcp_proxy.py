#!/usr/bin/env python3
"""
Simple TCP forwarder: listens on IPv4 port 54321 and forwards to a remote IPv6 host.
Usage:
  python tools/tcp_proxy.py --remote-host 2001:db8::1 --remote-port 5432 --local-port 54321

It listens on all interfaces, so other machines on your network can reach it too.

Keep it running while containers need DB access.
"""
import argparse
import socket
import threading

BUFFER_SIZE = 65536


def handle_connection(client_sock, remote_host, remote_port):
    try:
        # connect to remote (this can be IPv6)
        remote_sock = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
        remote_sock.connect((remote_host, remote_port, 0, 0))
    except Exception as e:
        print('Failed to connect to remote:', e)
        client_sock.close()
        return

    def forward(src, dst):
        try:
            while True:
                data = src.recv(BUFFER_SIZE)
                if not data:
                    break
                dst.sendall(data)
        except Exception:
            pass
        finally:
            try:
                dst.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass

    t1 = threading.Thread(target=forward, args=(client_sock, remote_sock))
    t2 = threading.Thread(target=forward, args=(remote_sock, client_sock))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    client_sock.close()
    remote_sock.close()


def run_proxy(local_port, remote_host, remote_port):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    # Bind to all interfaces so Docker containers can reach the proxy via the host
    server.bind(('0.0.0.0', local_port))
    server.listen(5)
    print(f'Proxy listening on 0.0.0.0:{local_port} -> [{remote_host}]:{remote_port}')
    try:
        while True:
            client_sock, addr = server.accept()
            t = threading.Thread(target=handle_connection, args=(client_sock, remote_host, remote_port))
            t.daemon = True
            t.start()
    finally:
        server.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--remote-host', required=True, help='Remote IPv6 host (no brackets)')
    parser.add_argument('--remote-port', type=int, default=5432)
    parser.add_argument('--local-port', type=int, default=54321)
    args = parser.parse_args()
    run_proxy(args.local_port, args.remote_host, args.remote_port)
