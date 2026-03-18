from http.server import BaseHTTPRequestHandler, HTTPServer
import socket
from threading import Thread
import json
import urllib.parse
import mimetypes
from pathlib import Path
from datetime import datetime
import logging

HTTP_PORT = 3000
HTTP_HOST = '0.0.0.0'
SOCKET_PORT = 5000
SOCKET_HOST = '127.0.0.1'
BUFF_SIZE = 1024

BASE_DIR = Path()
storage_dir = Path('storage')
data_file = storage_dir / 'data.json'
storage_dir.mkdir(parents=True, exist_ok=True)
if not data_file.exists():
    data_file.write_text("{}", encoding='utf-8')

class MyFirstServer(BaseHTTPRequestHandler):


    def do_GET(self):
        route = urllib.parse.urlparse(self.path) #router
        match route.path:
            case '/':
                self.send_html('index.html')
            case '/message':
                self.send_html('message.html')
            case _:
                file = BASE_DIR.joinpath(route.path[1:])
                if file.exists():
                    self.send_static(file)
                else:
                    self.send_html('error.html', 404)


    def send_static(self, filename, status_code = 200):
        self.send_response(status_code)
        mime_type, *_ = mimetypes.guess_type(filename)
        if mime_type:
            self.send_header('Content-type', mime_type)
        else:
            self.send_header('Content-type', 'text/plain')
        self.end_headers()
        with open(filename, 'rb') as file:
            self.wfile.write(file.read())
        

    def send_html(self, filename, status_code = 200):
        self.send_response(status_code)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        with open(filename, 'rb') as file:
            self.wfile.write(file.read())


    def do_POST(self):
        size = self.headers.get('Content-length')
        data = self.rfile.read(int(size))
        client_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        client_sock.sendto(data, (SOCKET_HOST, SOCKET_PORT))
        client_sock.close()
        
        self.send_response(302)
        self.send_header('Location', '/')
        self.end_headers()        


def save_data(data):
    parser_data = urllib.parse.unquote_plus(data.decode())
    datetime_now = datetime.now().strftime(format='%Y-%m-%d %H:%M:%S')
    try:
        dict_without_time = {key: value for key, value in [el.split('=') for el in parser_data.split('&')]}
        parse_dict = {datetime_now: dict_without_time}
        
        with open('storage/data.json', 'w', encoding='utf-8') as file:
            json.dump(parse_dict, file, ensure_ascii=False, indent=4)
    except (ValueError, OSError) as error:
        logging.error(error)


def run_http_server(host, port):
    address = (host, port)
    http_server = HTTPServer(address, MyFirstServer)
    logging.info('Starting HTTP server')
    try:
        http_server.serve_forever()

    except KeyboardInterrupt:
        http_server.server_close()


def run_sock_server(host, port):
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((host, port))
    logging.info('Starting Socket-Server')
    try:
        while True:
            mess, address = server_socket.recvfrom(BUFF_SIZE)
            save_data(mess)
    except KeyboardInterrupt:
        pass
    finally:
        logging.info('Socket closed')
        server_socket.close() 

if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG, format='%(threadName)s %(message)s')


    server = Thread(target=run_http_server, args=(HTTP_HOST, HTTP_PORT))
    server.start()

    sock_server = Thread(target=run_sock_server, args=(SOCKET_HOST, SOCKET_PORT))
    sock_server.start()