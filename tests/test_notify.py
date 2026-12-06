"""
End-to-end tests: SMTP in, Apprise notification out to a local HTTP server.
"""

import base64
import json
import logging
import smtplib
import socket
import threading
import typing as typ
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from pathlib import Path
from urllib.parse import parse_qs

import pytest
from aiosmtpd.controller import Controller

from mailrise.config import load_config
from mailrise.smtp import AppriseHandler


_logger = logging.getLogger(__name__)


class _Request(typ.NamedTuple):
    path: str
    headers: typ.Dict[str, str]
    payload: typ.Any


class _HTTPCollector:
    """A local HTTP server that records every POST request it receives."""

    def __init__(self, status: int = 200) -> None:
        self.requests: typ.List[_Request] = []
        collector = self

        class Handler(BaseHTTPRequestHandler):
            """Records the request and answers with the configured status."""
            # pylint: disable=invalid-name
            def do_POST(self) -> None:
                length = int(self.headers.get('Content-Length', 0))
                raw = self.rfile.read(length)
                collector.requests.append(_Request(
                    path=self.path,
                    headers={k.lower(): v for k, v in self.headers.items()},
                    payload=_decode(self.headers.get('Content-Type', ''), raw)))
                body = b'{}'
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args: typ.Any) -> None:
                pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self) -> '_HTTPCollector':
        self.thread.start()
        return self

    def __exit__(self, *args: typ.Any) -> None:
        self.server.shutdown()
        self.server.server_close()


def _decode(content_type: str, raw: bytes) -> typ.Any:
    """Decode a JSON or URL-encoded form request body."""
    if content_type.startswith('application/json'):
        return json.loads(raw)
    if content_type.startswith('application/x-www-form-urlencoded'):
        return {key: values[0] for key, values in parse_qs(raw.decode()).items()}
    return raw


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def _send_mail(config_yaml: str, to_addr: str, subject: str, body: str,
               attachment: typ.Optional[Path] = None) -> None:
    """Start Mailrise with the given configuration and send it one email."""
    config = load_config(_logger, StringIO(config_yaml))
    port = _free_port()
    controller = Controller(
        AppriseHandler(config=config), hostname='127.0.0.1', port=port,
        decode_data=False)
    controller.start()
    try:
        msg = EmailMessage()
        msg['From'] = 'Backup Server <backup@example.com>'
        msg['To'] = to_addr
        msg['Subject'] = subject
        msg.set_content(body)
        if attachment is not None:
            msg.add_attachment(attachment.read_bytes(), maintype='image',
                               subtype='jpeg', filename=attachment.name)
        with smtplib.SMTP('127.0.0.1', port, timeout=30) as smtp:
            smtp.send_message(msg)
    finally:
        controller.stop()


def test_json_notification() -> None:
    """A wildcard config forwards an email with an attachment to a json://
    target."""
    image = Path(__file__).parent/'bridge.jpg'
    with _HTTPCollector() as http:
        config = f"""
            configs:
              "*@*":
                urls:
                  - json://127.0.0.1:{http.port}/hook
                mailrise:
                  title_template: "$subject"
            """
        _send_mail(config, 'anything.warning@whatever.example',
                   'Disk almost full', 'Only 1% left.', attachment=image)

    assert len(http.requests) == 1
    request = http.requests[0]
    assert request.path == '/hook'
    assert request.payload['title'] == 'Disk almost full'
    assert request.payload['message'] == 'Only 1% left.'
    assert request.payload['type'] == 'warning'
    attachments = request.payload['attachments']
    assert len(attachments) == 1
    assert attachments[0]['filename'] == 'bridge.jpg'
    assert base64.b64decode(attachments[0]['base64']) == image.read_bytes()


def test_apprise_api_notification() -> None:
    """A wildcard config forwards an email to an Apprise API server."""
    with _HTTPCollector() as http:
        config = f"""
            configs:
              "*@*":
                urls:
                  - apprise://127.0.0.1:{http.port}/mykey
                  - apprise://127.0.0.1:{http.port}/oldkey?version=1
            """
        _send_mail(config, 'alerts@example.com', 'Backup finished', 'All good.')

    title = 'Backup finished (Backup Server <backup@example.com>)'
    assert len(http.requests) == 2
    by_path = {request.path: request for request in http.requests}

    # Apprise API v2 servers: the key travels in a header, not in the path.
    request = by_path['/notify']
    assert request.headers['x-apprise-config-id'] == 'mykey'
    assert request.payload['title'] == title
    assert request.payload['body'] == 'All good.'
    assert request.payload['type'] == 'info'

    # Apprise API v1 servers (?version=1): the key is part of the path.
    request = by_path['/notify/oldkey']
    assert request.payload['title'] == title
    assert request.payload['body'] == 'All good.'


def test_failed_notification() -> None:
    """A failed notification is reported back to the SMTP client."""
    with _HTTPCollector(status=500) as http:
        config = f"""
            configs:
              "*@*":
                urls:
                  - json://127.0.0.1:{http.port}/
            """
        with pytest.raises(smtplib.SMTPDataError) as exc_info:
            _send_mail(config, 'alerts@example.com', 'Will fail', 'Body')

    assert exc_info.value.smtp_code == 450
    assert len(http.requests) >= 1
