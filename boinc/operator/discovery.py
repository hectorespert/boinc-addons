import http.client
import json
import logging
import os
import socket

# The integration whose domain this is gets the config flow Home Assistant opens for the announcement,
# so it has to match both `discovery:` in config.yaml (Supervisor answers 403 otherwise) and the
# domain of the BOINC integration that implements `async_step_hassio`.
SERVICE = 'boinc'

# The client's GUI RPC port. The integration needs it as an int.
GUI_RPC_PORT = 31416

SUPERVISOR_HOST = 'supervisor'

# Supervisor answers both calls from memory, so a slow reply means something is wrong. The deadline
# only keeps a stuck Supervisor from holding up the operator, which is otherwise done by now.
SUPERVISOR_TIMEOUT = 10


class SupervisorError(Exception):
    pass


class UnixHTTPConnection(http.client.HTTPConnection):

    def __init__(self, path: str, timeout: float):
        super().__init__(SUPERVISOR_HOST, timeout=timeout)
        self.unix_path = path

    def connect(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        try:
            sock.connect(self.unix_path)
        except OSError:
            sock.close()
            raise
        self.sock = sock


def open_supervisor_connection(environ) -> tuple[http.client.HTTPConnection, dict] | None:
    # Since Supervisor 2026.11.1 every app gets its own Unix socket, and the token-over-TCP path is
    # being retired: an app can already opt out of it, and Supervisor plans to make that the default.
    # So the socket comes first, and the token is the fallback for older Supervisors. On the socket
    # the connection itself identifies the app, so no token is sent.
    socket_path = environ.get('SUPERVISOR_SOCKET')
    if socket_path and os.path.exists(socket_path):
        return UnixHTTPConnection(socket_path, SUPERVISOR_TIMEOUT), {}

    token = environ.get('SUPERVISOR_TOKEN')
    if token:
        return http.client.HTTPConnection(SUPERVISOR_HOST, timeout=SUPERVISOR_TIMEOUT), {'Authorization': f'Bearer {token}'}

    return None


def supervisor_request(connection: http.client.HTTPConnection, headers: dict, method: str, path: str, body: dict | None = None):
    headers = dict(headers)
    payload = None
    if body is not None:
        payload = json.dumps(body)
        headers['Content-Type'] = 'application/json'

    try:
        connection.request(method, path, body=payload, headers=headers)
        response = connection.getresponse()
        raw = response.read()
    except (OSError, http.client.HTTPException) as e:
        raise SupervisorError(f'{method} {path} failed: {e}') from e
    finally:
        connection.close()

    try:
        reply = json.loads(raw)
    except ValueError:
        reply = None

    if response.status != 200 or not isinstance(reply, dict) or reply.get('result') != 'ok':
        message = reply.get('message') if isinstance(reply, dict) else None
        raise SupervisorError(f'{method} {path} answered {response.status}: {message or "unexpected reply"}')

    return reply.get('data')


def read_gui_rpc_password(data_folder: str) -> str | None:
    # Read the way the client itself reads it: the first line, stripped of whitespace. The client has
    # already answered GUI RPC by the time this runs, and it writes a generated password before it
    # starts listening, so a missing file is not a race worth waiting out.
    try:
        with open(f'{data_folder}/gui_rpc_auth.cfg') as f:
            return f.readline().strip()
    except FileNotFoundError:
        return None


def announce_to_home_assistant(data_folder: str, environ=os.environ) -> bool:
    """Tell Home Assistant this client exists, so the BOINC integration offers to set it up.

    Sent on every start, not only the first, because that is how a changed password reaches an
    integration entry that already exists: it updates host, port and password and reloads. Every
    failure is logged and swallowed, since BOINC computes the same with or without it.
    """
    opened = open_supervisor_connection(environ)
    if opened is None:
        logging.debug(f'Not running under Home Assistant Supervisor, skipping discovery')
        return False

    password = read_gui_rpc_password(data_folder)
    if not password:
        # With no password, anything that reaches the client from the host network would control
        # it, so Home Assistant was deliberately not allowed in remote_hosts.cfg either.
        logging.warning(f'Not announcing this BOINC client to Home Assistant: its GUI RPC password is empty')
        return False

    connection, headers = opened
    try:
        info = supervisor_request(connection, headers, 'GET', '/addons/self/info')
        hostname = info.get('hostname') if isinstance(info, dict) else None
        if not hostname:
            raise SupervisorError(f'GET /addons/self/info returned no hostname')

        connection, headers = open_supervisor_connection(environ)
        supervisor_request(connection, headers, 'POST', '/discovery', {
            'service': SERVICE,
            'config': {
                'host': hostname,
                'port': GUI_RPC_PORT,
                'password': password,
            },
        })
    except SupervisorError as e:
        logging.warning(f'Could not announce this BOINC client to Home Assistant: {e}')
        return False

    logging.info(f'Announced this BOINC client to Home Assistant as {hostname}:{GUI_RPC_PORT}')
    return True
