"""Verify package metadata, optional dependencies, and the installed README example."""

from __future__ import annotations

import argparse
import importlib.util
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import distribution
from io import BytesIO
from pathlib import Path
from threading import Thread
from zipfile import ZipFile

import playwright_utils
from playwright_utils.auth import AuthOptions, AuthProvider, AuthSession, LoginContext, StorageState
from playwright_utils.files import (
    FileReadError,
    extract_zip,
    read_csv_content,
    read_pdf,
    read_xlsx,
    read_zip,
)
from playwright_utils.schema import ValidateSchemaOptions, ValidationMode, validate_schema

OPTIONAL_MODULES = (
    "defusedxml",
    "jsonschema",
    "openpyxl",
    "pypdf",
    "pytest",
    "referencing",
    "yaml",
)


class ReadyHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path != "/health":
            self.send_error(404)
            return
        body = b'{"status": "ready"}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class LocalAuthProvider(AuthProvider):
    """Create deterministic storage state without contacting an identity service."""

    def login(self, context: LoginContext) -> StorageState:
        return StorageState.of_cookie("test-session", context.user, "127.0.0.1")

    def extract_token(self, state: StorageState) -> str | None:
        return state.cookie("test-session")

    def is_expired(self, token: str) -> bool:
        return False


def check_schema(consumer: Path, *, extras: bool) -> None:
    yaml_schema = consumer / "ready.yml"
    yaml_schema.write_text("type: object\nrequired: [status]\n", encoding="utf-8")
    options = ValidateSchemaOptions(mode=ValidationMode.RETURN)
    for schema in ({"type": "object", "required": ["status"]}, yaml_schema):
        result = validate_schema(schema, {"status": "ready"}, options)
        assert result.success == extras, result
        if not extras:
            assert "[schema]" in result.errors[0].message, result


def check_files(*, extras: bool) -> None:
    assert read_csv_content("id,status\n1,ready\n").rows == ({"id": "1", "status": "ready"},)
    data = BytesIO()
    with ZipFile(data, mode="w") as archive:
        archive.writestr("status.txt", "ready")
    zipped = data.getvalue()
    assert read_zip(zipped).entries == ("status.txt",)
    assert extract_zip(zipped, "status.txt") == b"ready"
    if not extras:
        for reader in (read_pdf, read_xlsx):
            try:
                reader(b"")
            except FileReadError as error:
                assert "[files]" in str(error), error
            else:
                raise AssertionError(f"{reader.__name__} must report the missing extra")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_name")
    parser.add_argument("version")
    parser.add_argument("example", type=Path)
    parser.add_argument("--extras", action="store_true")
    args = parser.parse_args()
    installed = distribution(args.project_name)
    assert installed.version == args.version, (installed.version, args.version)
    assert set(installed.metadata.get_all("Provides-Extra") or ()) == {"files", "pytest", "schema"}
    assert Path(playwright_utils.__file__).is_relative_to(Path(sys.prefix)), playwright_utils
    assert (Path(playwright_utils.__file__).parent / "py.typed").is_file()
    for module in OPTIONAL_MODULES:
        available = importlib.util.find_spec(module) is not None
        assert available == args.extras, f"{module}: expected available={args.extras}"
    if args.extras:
        installed.entry_points.select(group="pytest11", name="playwright_utils")[
            "playwright_utils"
        ].load()

    consumer = args.example.parent
    session = AuthSession(LocalAuthProvider(), storage_dir=consumer / "auth")
    assert session.token(AuthOptions(user="reader", environment="local")) == "reader"
    check_schema(consumer, extras=args.extras)
    check_files(extras=args.extras)

    with ThreadingHTTPServer(("127.0.0.1", 0), ReadyHandler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
        thread.start()
        try:
            example = compile(args.example.read_text(encoding="utf-8"), str(args.example), "exec")
            exec(example, {"base_url": f"http://127.0.0.1:{server.server_port}"})
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
