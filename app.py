"""
TaosDrive - Servidor minimalista en Python para compartir una carpeta en tu red
local: navegar, subir y descargar ficheros/carpetas desde cualquier dispositivo.

No requiere ninguna dependencia externa (solo librería estándar).

Uso:
    Doble clic en start_taosdrive.bat (Windows) o start_taosdrive.command (macOS)
    o por terminal: python app.py [ruta_carpeta] [--no-browser]
"""

import io
import json
import mimetypes
import os
import re
import socket
import string
import sys
import threading
import webbrowser
import zipfile
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, quote, unquote, urlparse

HOST = "0.0.0.0"
PORT = 8070

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
CONFIG_PATH = BASE_DIR / "config.json"

# Se rellena al arrancar (leyendo config.json o Downloads por defecto) y puede
# cambiar en caliente desde el asistente /setup sin reiniciar el servidor.
ROOT_DIR: Optional[Path] = None


def get_default_downloads_dir() -> Path:
    """Devuelve la carpeta Downloads/Descargas del usuario en Windows, macOS o Linux."""
    home = Path.home()
    for name in ("Downloads", "Descargas"):
        candidate = home / name
        if candidate.is_dir():
            return candidate
    return home


def get_local_ip() -> str:
    """Detecta la IP local en la red LAN para compartirla con otros dispositivos."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip:
            return ip
    except OSError:
        pass
    return "127.0.0.1"


class PathNotAllowedError(Exception):
    """Se lanza cuando una ruta solicitada intenta salir de ROOT_DIR."""


class RootNotConfiguredError(Exception):
    """Se lanza cuando se solicita una operación sobre archivos sin que
    todavía se haya configurado la carpeta base a compartir."""


def load_root_folder() -> Optional[Path]:
    """Lee la carpeta base guardada en config.json, si existe y sigue siendo válida."""
    if not CONFIG_PATH.exists():
        return None

    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        raw_path = data.get("root_folder")
        if not raw_path:
            return None
        path = Path(raw_path)
        return path if path.is_dir() else None
    except (json.JSONDecodeError, OSError):
        return None


def save_root_folder(path: Path) -> None:
    CONFIG_PATH.write_text(json.dumps({"root_folder": str(path)}), encoding="utf-8")


def list_available_drives() -> list:
    """Lista las unidades disponibles en Windows, o la raíz '/' en otros SO."""
    if os.name == "nt":
        drives = []
        for letter in string.ascii_uppercase:
            drive = f"{letter}:/"
            if Path(drive).is_dir():
                drives.append({"name": drive, "full_path": drive})
        return drives
    return [{"name": "/", "full_path": "/"}]


def suggest_default_root() -> str:
    """Sugiere la carpeta Downloads/Descargas del sistema por defecto."""
    return str(get_default_downloads_dir())


def set_root_folder(raw_path: str) -> Path:
    """Valida (creando si es necesario) y establece la nueva carpeta base,
    persistiéndola para arranques futuros."""
    path = Path(raw_path).expanduser().resolve()

    if path.exists() and not path.is_dir():
        raise ValueError(f"'{path}' existe pero no es una carpeta.")

    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)

    global ROOT_DIR
    ROOT_DIR = path
    save_root_folder(path)
    return path


def resolve_safe_path(relative_path: str) -> Path:
    """Resuelve una ruta relativa dentro de ROOT_DIR, evitando path traversal."""
    if ROOT_DIR is None:
        raise RootNotConfiguredError()

    relative_path = (relative_path or "").strip().lstrip("/\\")
    candidate = (ROOT_DIR / relative_path).resolve()

    if candidate != ROOT_DIR and ROOT_DIR not in candidate.parents:
        raise PathNotAllowedError(relative_path)

    return candidate


def format_size(num_bytes: int) -> str:
    step = 1024.0
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < step:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= step
    return f"{size:.1f} PB"


def parse_multipart(body: bytes, boundary: bytes):
    """Parser mínimo de multipart/form-data (sin dependencias externas).

    Devuelve (fields, files) donde:
      - fields: dict[str, list[str]] con los campos de texto recibidos.
      - files: list[tuple[str, bytes]] con (nombre_de_fichero, contenido) en
        el mismo orden en que llegaron.
    """
    fields: dict[str, list[str]] = {}
    files: list[tuple[str, bytes]] = []

    delimiter = b"--" + boundary
    parts = body.split(delimiter)

    for raw_part in parts:
        if not raw_part or raw_part in (b"--\r\n", b"--"):
            continue

        part = raw_part[2:] if raw_part.startswith(b"\r\n") else raw_part
        header_end = part.find(b"\r\n\r\n")
        if header_end == -1:
            continue

        header_block = part[:header_end]
        content = part[header_end + 4:]
        if content.endswith(b"\r\n"):
            content = content[:-2]

        headers = {}
        for line in header_block.split(b"\r\n"):
            if b":" in line:
                key, _, value = line.partition(b":")
                headers[key.strip().lower().decode("ascii", "ignore")] = value.strip().decode("utf-8", "ignore")

        disposition = headers.get("content-disposition", "")
        name_match = re.search(r'name="([^"]*)"', disposition)
        filename_match = re.search(r'filename="([^"]*)"', disposition)

        if not name_match:
            continue
        field_name = name_match.group(1)

        if filename_match:
            files.append((filename_match.group(1), content))
        else:
            fields.setdefault(field_name, []).append(content.decode("utf-8", errors="replace"))

    return fields, files


class TaosDriveRequestHandler(BaseHTTPRequestHandler):
    server_version = "TaosDrive/1.0"

    # --- Helpers de respuesta -------------------------------------------------

    def _send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, data: bytes, content_type: str, download_name: Optional[str] = None):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if download_name:
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(download_name)}")
        self.end_headers()
        self.wfile.write(data)

    def _send_file(self, path: Path, download_name: str):
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        data = path.read_bytes()
        self._send_bytes(data, content_type, download_name=download_name)

    def _send_static_file(self, path: Path):
        if not path.exists() or not path.is_file():
            self._send_json({"success": False, "message": "No encontrado."}, status=404)
            return
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript",):
            content_type += "; charset=utf-8"
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _error(self, status: int, message: str):
        self._send_json({"success": False, "message": message}, status=status)

    # --- Routing ---------------------------------------------------------------

    def do_GET(self):
        parsed = urlparse(self.path)
        route = parsed.path
        query = parse_qs(parsed.query)

        try:
            if route == "/":
                template = "index.html" if ROOT_DIR is not None else "setup.html"
                self._send_static_file(TEMPLATES_DIR / template)
            elif route == "/setup":
                self._send_static_file(TEMPLATES_DIR / "setup.html")
            elif route.startswith("/static/"):
                self._send_static_file(STATIC_DIR / route[len("/static/"):])
            elif route == "/api/list":
                self._handle_list(query)
            elif route == "/api/download":
                self._handle_download(query)
            elif route == "/api/browse":
                self._handle_browse(query)
            elif route == "/api/default-root":
                self._send_json({"success": True, "path": suggest_default_root()})
            elif route == "/api/root-info":
                lan_ip = get_local_ip()
                self._send_json({
                    "success": True,
                    "configured": ROOT_DIR is not None,
                    "root": str(ROOT_DIR) if ROOT_DIR else None,
                    "lan_url": f"http://{lan_ip}:{PORT}",
                })
            else:
                self._error(404, "Ruta no encontrada.")
        except PathNotAllowedError:
            self._error(400, "Ruta no permitida.")
        except RootNotConfiguredError:
            self._error(409, "La carpeta base todavía no ha sido configurada.")
        except Exception as exc:  # noqa: BLE001 - respuesta genérica de error
            self._error(500, f"Error interno: {exc}")

    def do_POST(self):
        parsed = urlparse(self.path)
        route = parsed.path
        query = parse_qs(parsed.query)

        try:
            if route == "/api/upload":
                self._handle_upload(query)
            elif route == "/api/set-root":
                self._handle_set_root()
            else:
                self._error(404, "Ruta no encontrada.")
        except PathNotAllowedError:
            self._error(400, "Ruta no permitida.")
        except RootNotConfiguredError:
            self._error(409, "La carpeta base todavía no ha sido configurada.")
        except Exception as exc:  # noqa: BLE001 - respuesta genérica de error
            self._error(500, f"Error interno: {exc}")

    # --- Handlers ----------------------------------------------------------------

    def _handle_list(self, query: dict):
        relative_path = query.get("path", [""])[0]
        target_dir = resolve_safe_path(unquote(relative_path))

        if not target_dir.exists() or not target_dir.is_dir():
            self._error(404, "La carpeta no existe.")
            return

        items = []
        for entry in sorted(target_dir.iterdir(), key=lambda e: (e.is_file(), e.name.lower())):
            stat = entry.stat()
            item_relpath = str(entry.relative_to(ROOT_DIR)).replace("\\", "/")
            items.append({
                "name": entry.name,
                "is_dir": entry.is_dir(),
                "formatted_size": format_size(stat.st_size) if entry.is_file() else "-",
                "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
                "relpath": item_relpath,
            })

        clean_relpath = str(target_dir.relative_to(ROOT_DIR)).replace("\\", "/")
        if clean_relpath == ".":
            clean_relpath = ""

        self._send_json({"success": True, "path": clean_relpath, "items": items})

    def _handle_download(self, query: dict):
        relative_path = query.get("path", [""])[0]
        target = resolve_safe_path(unquote(relative_path))

        if not target.exists():
            self._error(404, "El elemento no existe.")
            return

        if target.is_file():
            self._send_file(target, download_name=target.name)
            return

        # Es una carpeta: se comprime entera en memoria y se descarga como .zip
        buffer = io.BytesIO()
        folder_name = target.name if target != ROOT_DIR else "compartido"

        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for file_path in target.rglob("*"):
                if file_path.is_file():
                    arcname = str(Path(folder_name) / file_path.relative_to(target))
                    zip_file.write(file_path, arcname)

        self._send_bytes(buffer.getvalue(), "application/zip", download_name=f"{folder_name}.zip")

    def _handle_upload(self, query: dict):
        relative_path = query.get("path", [""])[0]
        target_dir = resolve_safe_path(unquote(relative_path))

        if not target_dir.exists() or not target_dir.is_dir():
            self._error(404, "La carpeta de destino no existe.")
            return

        content_type = self.headers.get("Content-Type", "")
        boundary_match = re.search(r'boundary="?([^";]+)"?', content_type)
        if "multipart/form-data" not in content_type or not boundary_match:
            self._error(400, "Se esperaba multipart/form-data.")
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)
        boundary = boundary_match.group(1).encode("utf-8")

        fields, files = parse_multipart(body, boundary)
        relpaths = fields.get("relpaths", [])

        if not files:
            self._error(400, "No se recibió ningún fichero.")
            return

        saved = 0
        for index, (filename, content) in enumerate(files):
            relpath = relpaths[index] if index < len(relpaths) and relpaths[index] else filename
            relpath = relpath.replace("\\", "/").lstrip("/")

            # Evita path traversal y componentes vacíos ("..", ".").
            parts = [p for p in relpath.split("/") if p not in ("", ".", "..")]
            if not parts:
                continue

            destination = target_dir.joinpath(*parts).resolve()
            if destination != target_dir and target_dir not in destination.parents:
                continue

            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content)
            saved += 1

        self._send_json({"success": True, "message": f"{saved} fichero(s) subido(s) correctamente."})

    def _handle_browse(self, query: dict):
        """Explorador de carpetas del sistema para el asistente visual /setup.
        Sin path -> lista las unidades disponibles (Windows) o la raíz (otros SO)."""
        raw_path = unquote(query.get("path", [""])[0])

        if not raw_path:
            self._send_json({"success": True, "current_path": None, "parent_path": None,
                              "entries": list_available_drives()})
            return

        current = Path(raw_path)
        if not current.is_dir():
            self._send_json({"success": True, "current_path": None, "parent_path": None,
                              "entries": list_available_drives()})
            return

        entries = []
        try:
            for entry in sorted(current.iterdir(), key=lambda e: e.name.lower()):
                try:
                    if entry.is_dir():
                        entries.append({"name": entry.name, "full_path": str(entry)})
                except OSError:
                    continue
        except OSError:
            pass

        parent = current.parent
        parent_path = str(parent) if parent != current else None

        self._send_json({"success": True, "current_path": str(current), "parent_path": parent_path, "entries": entries})

    def _handle_set_root(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except json.JSONDecodeError:
            self._error(400, "JSON inválido.")
            return

        raw_path = (payload.get("path") or "").strip()
        if not raw_path:
            self._error(400, "Debes indicar una ruta válida.")
            return

        try:
            path = set_root_folder(raw_path)
        except ValueError as exc:
            self._error(400, str(exc))
            return

        self._send_json({"success": True, "path": str(path)})

    # Silencia el log por defecto de BaseHTTPRequestHandler (usamos el nuestro).
    def log_message(self, format, *args):  # noqa: A002 - firma fija de la clase base
        print(f"[{self.client_address[0]}] {format % args}")


def main():
    global ROOT_DIR

    args = [a for a in sys.argv[1:] if a != "--no-browser"]
    no_browser = "--no-browser" in sys.argv[1:]

    if args:
        try:
            ROOT_DIR = set_root_folder(args[0])
        except ValueError as exc:
            print(f"Error en la ruta indicada: {exc}")
            sys.exit(1)
    else:
        ROOT_DIR = load_root_folder()
        if ROOT_DIR is None:
            ROOT_DIR = get_default_downloads_dir()

    lan_ip = get_local_ip()
    lan_url = f"http://{lan_ip}:{PORT}"
    local_url = f"http://localhost:{PORT}"

    print("\n============================================================")
    print("                  TaosDrive está listo.")
    print(f"  Carpeta compartida : {ROOT_DIR}")
    print(f"  URL en red local   : {lan_url}  <-- Usa esta en otro PC/móvil")
    print(f"  URL en este equipo : {local_url}")
    print("============================================================\n")

    server = ThreadingHTTPServer((HOST, PORT), TaosDriveRequestHandler)

    if not no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(local_url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
        server.shutdown()


if __name__ == "__main__":
    main()
