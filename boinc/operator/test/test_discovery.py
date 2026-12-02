import json
import logging
import os
import socketserver
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler

from discovery import GUI_RPC_PORT, SERVICE, announce_to_home_assistant, open_supervisor_connection, read_gui_rpc_password


class FakeSupervisor:
    """A Supervisor API on a Unix socket, the way Supervisor hands one to every app since 2026.11.1.

    Records each request, and answers the two calls the operator makes the way Supervisor does:
    a JSON envelope with `result` and `data`.
    """

    def __init__(self, socket_path: str, hostname: str = 'abcd1234-boinc', discovery_status: int = 200):
        self.requests = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

            def reply(self, status: int, body: dict):
                payload = json.dumps(body).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_GET(self):
                fake.requests.append(('GET', self.path, dict(self.headers), None))
                if self.path == '/addons/self/info':
                    self.reply(200, {'result': 'ok', 'data': {'hostname': hostname}})
                else:
                    self.reply(404, {'result': 'error', 'message': 'not found'})

            def do_POST(self):
                length = int(self.headers.get('Content-Length', 0))
                body = json.loads(self.rfile.read(length))
                fake.requests.append(('POST', self.path, dict(self.headers), body))
                if discovery_status != 200:
                    self.reply(discovery_status, {'result': 'error', 'message': 'Apps must list services they provide via discovery in their config!'})
                else:
                    self.reply(200, {'result': 'ok', 'data': {'uuid': 'a-uuid'}})

        class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
            daemon_threads = True

            # BaseHTTPRequestHandler reads client_address[0], which a Unix socket leaves empty.
            def get_request(self):
                request, _ = super().get_request()
                return request, ('fake', 0)

        self.server = Server(socket_path, Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()

    @property
    def discovery_bodies(self) -> list:
        return [body for method, path, _, body in self.requests if method == 'POST' and path == '/discovery']


def write_password(data_folder: str, content: str) -> None:
    with open(f'{data_folder}/gui_rpc_auth.cfg', 'w') as f:
        f.write(content)


class OpenSupervisorConnectionTestCase(unittest.TestCase):

    def test_prefers_the_socket_and_sends_no_token_on_it(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            socket_path = f'{tmp_dir}/supervisor.sock'
            open(socket_path, 'w').close()
            connection, headers = open_supervisor_connection({'SUPERVISOR_SOCKET': socket_path, 'SUPERVISOR_TOKEN': 'token'})
            self.assertEqual(socket_path, connection.unix_path)
            self.assertEqual({}, headers)

    def test_falls_back_to_the_token_when_the_socket_is_missing(self):
        connection, headers = open_supervisor_connection({'SUPERVISOR_SOCKET': '/nonexistent/supervisor.sock', 'SUPERVISOR_TOKEN': 'token'})
        self.assertEqual('supervisor', connection.host)
        self.assertEqual({'Authorization': 'Bearer token'}, headers)

    def test_none_outside_supervisor(self):
        self.assertIsNone(open_supervisor_connection({}))


class ReadGuiRpcPasswordTestCase(unittest.TestCase):

    def test_strips_the_trailing_newline_the_operator_writes(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            write_password(tmp_dir, 'secret\n')
            self.assertEqual('secret', read_gui_rpc_password(tmp_dir))

    def test_reads_only_the_first_line_like_the_client(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            write_password(tmp_dir, '  secret \nignored\n')
            self.assertEqual('secret', read_gui_rpc_password(tmp_dir))

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            self.assertIsNone(read_gui_rpc_password(tmp_dir))


class AnnounceToHomeAssistantTestCase(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.data_folder = self.tmp_dir.name
        self.socket_path = f'{self.data_folder}/supervisor.sock'
        self.environ = {'SUPERVISOR_SOCKET': self.socket_path}

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_announces_hostname_port_and_password(self):
        write_password(self.data_folder, 'secret\n')
        with FakeSupervisor(self.socket_path) as supervisor:
            self.assertTrue(announce_to_home_assistant(self.data_folder, self.environ))

        self.assertEqual([{
            'service': SERVICE,
            'config': {'host': 'abcd1234-boinc', 'port': GUI_RPC_PORT, 'password': 'secret'},
        }], supervisor.discovery_bodies)
        self.assertIsInstance(supervisor.discovery_bodies[0]['config']['port'], int)

    def test_never_logs_the_password(self):
        write_password(self.data_folder, 'very-secret-password\n')
        with FakeSupervisor(self.socket_path), self.assertLogs(level=logging.DEBUG) as logs:
            announce_to_home_assistant(self.data_folder, self.environ)
        self.assertNotIn('very-secret-password', '\n'.join(logs.output))

    def test_a_rejected_announcement_is_a_warning_not_a_failure(self):
        write_password(self.data_folder, 'secret\n')
        with FakeSupervisor(self.socket_path, discovery_status=403), self.assertLogs(level=logging.WARNING) as logs:
            self.assertFalse(announce_to_home_assistant(self.data_folder, self.environ))
        self.assertIn('403', '\n'.join(logs.output))

    def test_an_unreachable_supervisor_is_a_warning_not_a_failure(self):
        write_password(self.data_folder, 'secret\n')
        # A socket file nothing listens on: the connect is refused.
        open(self.socket_path, 'w').close()
        with self.assertLogs(level=logging.WARNING):
            self.assertFalse(announce_to_home_assistant(self.data_folder, self.environ))

    def test_no_hostname_announces_nothing(self):
        write_password(self.data_folder, 'secret\n')
        with FakeSupervisor(self.socket_path, hostname='') as supervisor, self.assertLogs(level=logging.WARNING):
            self.assertFalse(announce_to_home_assistant(self.data_folder, self.environ))
        self.assertEqual([], supervisor.discovery_bodies)

    def test_an_empty_password_announces_nothing(self):
        write_password(self.data_folder, '')
        with FakeSupervisor(self.socket_path) as supervisor, self.assertLogs(level=logging.WARNING):
            self.assertFalse(announce_to_home_assistant(self.data_folder, self.environ))
        self.assertEqual([], supervisor.requests)

    def test_outside_supervisor_does_nothing(self):
        write_password(self.data_folder, 'secret\n')
        self.assertFalse(announce_to_home_assistant(self.data_folder, {}))


if __name__ == '__main__':
    unittest.main()
