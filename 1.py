import functools
import http.server
import json
import os
import re
import shutil
import socket
import socketserver
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from datetime import datetime


def hide_console_window() -> None:
    if sys.platform == "win32":
        try:
            import ctypes

            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 0)
        except Exception:
            pass


def build_polyforge_icon_ico(icon_path: str) -> str:
    size = 32
    pixels = bytearray(size * size * 4)

    def set_px(x: int, y: int, r: int, g: int, b: int, a: int = 255) -> None:
        if 0 <= x < size and 0 <= y < size:
            idx = (y * size + x) * 4
            pixels[idx] = max(0, min(255, b))
            pixels[idx + 1] = max(0, min(255, g))
            pixels[idx + 2] = max(0, min(255, r))
            pixels[idx + 3] = max(0, min(255, a))

    def lerp(v0: float, v1: float, t: float) -> float:
        return v0 + (v1 - v0) * t

    def draw_aa_line(
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        col: tuple[int, int, int],
        width: float = 1.6,
    ) -> None:
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 3) + 1
        r0, g0, b0 = col
        for i in range(steps + 1):
            t = i / steps
            px = lerp(x0, x1, t)
            py = lerp(y0, y1, t)
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    gx = int(round(px + dx))
                    gy = int(round(py + dy))
                    dist = ((px - gx) ** 2 + (py - gy) ** 2) ** 0.5
                    if dist <= width:
                        alpha = int(255 * max(0.0, 1.0 - dist / (width + 0.35)))
                        if alpha > 0 and 0 <= gx < size and 0 <= gy < size:
                            idx = (gy * size + gx) * 4
                            dst_b = pixels[idx]
                            dst_g = pixels[idx + 1]
                            dst_r = pixels[idx + 2]
                            dst_a = pixels[idx + 3] / 255.0
                            sa = alpha / 255.0
                            out_a = sa + dst_a * (1.0 - sa)
                            if out_a > 0:
                                nr = int((r0 * sa + dst_r * dst_a * (1.0 - sa)) / out_a)
                                ng = int((g0 * sa + dst_g * dst_a * (1.0 - sa)) / out_a)
                                nb = int((b0 * sa + dst_b * dst_a * (1.0 - sa)) / out_a)
                                set_px(gx, gy, nr, ng, nb, int(out_a * 255))

    radius = 7.5
    for y in range(size):
        for x in range(size):
            cx = max(radius, min(size - 1 - radius, float(x)))
            cy = max(radius, min(size - 1 - radius, float(y)))
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d <= radius:
                t_bg = (x + y) / (2.0 * (size - 1))
                bg_r = int(lerp(15, 26, t_bg))
                bg_g = int(lerp(19, 34, t_bg))
                bg_b = int(lerp(30, 56, t_bg))
                set_px(x, y, bg_r, bg_g, bg_b, 255)
            elif d <= radius + 1.0:
                edge_a = int(255 * (1.0 - (d - radius)))
                set_px(x, y, 16, 20, 32, edge_a)

    border_col = (99, 102, 241)
    draw_aa_line(7.5, 1.5, 24.5, 1.5, border_col, 0.9)
    draw_aa_line(7.5, 30.5, 24.5, 30.5, border_col, 0.9)
    draw_aa_line(1.5, 7.5, 1.5, 24.5, border_col, 0.9)
    draw_aa_line(30.5, 7.5, 30.5, 24.5, border_col, 0.9)

    top = (16.0, 6.2)
    right = (25.2, 11.4)
    bottom = (16.0, 16.6)
    left = (6.8, 11.4)

    mid_right = (25.2, 17.8)
    mid_bottom = (16.0, 23.0)
    mid_left = (6.8, 17.8)

    low_right = (25.2, 22.2)
    low_bottom = (16.0, 27.4)
    low_left = (6.8, 22.2)

    indigo = (129, 140, 248)
    violet = (192, 132, 252)
    teal = (45, 212, 191)

    draw_aa_line(*top, *right, indigo, 1.85)
    draw_aa_line(*right, *bottom, indigo, 1.85)
    draw_aa_line(*bottom, *left, indigo, 1.85)
    draw_aa_line(*left, *top, indigo, 1.85)

    draw_aa_line(*left, *mid_left, indigo, 1.65)
    draw_aa_line(*right, *mid_right, indigo, 1.65)
    draw_aa_line(*bottom, *mid_bottom, indigo, 1.65)

    draw_aa_line(*mid_left, *mid_bottom, violet, 1.8)
    draw_aa_line(*mid_bottom, *mid_right, violet, 1.8)

    draw_aa_line(*low_left, *low_bottom, teal, 1.8)
    draw_aa_line(*low_bottom, *low_right, teal, 1.8)

    row_bytes = size * 4
    xor_bitmap = bytearray(size * row_bytes)
    for y in range(size):
        src_row = (size - 1 - y) * row_bytes
        dst_row = y * row_bytes
        xor_bitmap[dst_row : dst_row + row_bytes] = pixels[src_row : src_row + row_bytes]

    and_stride = ((size + 31) // 32) * 4
    and_mask = bytearray(size * and_stride)

    bmi_header_size = 40
    image_size = len(xor_bitmap) + len(and_mask)
    bmi_header = struct.pack(
        "<IIIHHIIIIII",
        bmi_header_size,
        size,
        size * 2,
        1,
        32,
        0,
        image_size,
        0,
        0,
        0,
        0,
    )

    ico_header = struct.pack("<HHH", 0, 1, 1)
    entry_offset = 6 + 16
    dir_entry = struct.pack(
        "<BBBBHHII",
        size,
        size,
        0,
        0,
        1,
        32,
        bmi_header_size + image_size,
        entry_offset,
    )

    with open(icon_path, "wb") as f:
        f.write(ico_header)
        f.write(dir_entry)
        f.write(bmi_header)
        f.write(xor_bitmap)
        f.write(and_mask)

    return icon_path


def get_base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def find_free_port(start_port: int = 5055, max_tries: int = 25) -> int:
    for offset in range(max_tries):
        port = start_port + offset
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Не вдалося знайти вільний порт для локального сервера.")


def resolve_start_html(root_dir: str) -> str:
    for candidate in ("html.html", "index.html"):
        if os.path.isfile(os.path.join(root_dir, candidate)):
            return candidate
    return "html.html"


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name.strip())
    return cleaned or f"project_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


class PolyForgeRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, root_dir: str, projects_dir: str, start_file: str, icon_path: str = "", **kwargs):
        self.root_dir = os.path.abspath(root_dir)
        self.projects_dir = os.path.abspath(projects_dir)
        self.start_file = start_file
        self.icon_path = icon_path
        super().__init__(*args, directory=self.root_dir, **kwargs)

    def end_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        clean_path = parsed.path.lstrip("/")

        if clean_path == "favicon.ico" and self.icon_path and os.path.isfile(self.icon_path):
            with open(self.icon_path, "rb") as f:
                ico_bytes = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "image/x-icon")
            self.send_header("Content-Length", str(len(ico_bytes)))
            self.end_headers()
            self.wfile.write(ico_bytes)
            return

        if clean_path == "api/projects":
            self._handle_list_projects()
            return

        if clean_path == "":
            target_file = os.path.join(self.root_dir, self.start_file)
            if os.path.isfile(target_file):
                self.path = "/" + urllib.parse.quote(self.start_file)
            else:
                self._send_missing_html_page()
                return

        super().do_GET()

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        clean_path = parsed.path.lstrip("/")

        if clean_path != "api/projects/save":
            self.send_error(404, "Endpoint not found")
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length)
            if raw_body:
                json.loads(raw_body.decode("utf-8"))

            query = urllib.parse.parse_qs(parsed.query)
            requested_name = query.get("name", [""])[0]
            base_name = sanitize_filename(requested_name)
            if not base_name.lower().endswith(".json"):
                base_name = f"{base_name}.polyforge.json"

            os.makedirs(self.projects_dir, exist_ok=True)
            save_path = os.path.join(self.projects_dir, base_name)

            with open(save_path, "wb") as f:
                f.write(raw_body)

            payload = json.dumps({"ok": True, "file": base_name}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except Exception as exc:
            err_payload = json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False).encode("utf-8")
            self.send_response(400)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(err_payload)))
            self.end_headers()
            self.wfile.write(err_payload)

    def _handle_list_projects(self) -> None:
        os.makedirs(self.projects_dir, exist_ok=True)
        files = sorted(
            name for name in os.listdir(self.projects_dir)
            if name.lower().endswith(".json") and os.path.isfile(os.path.join(self.projects_dir, name))
        )
        payload = json.dumps({"projects": files}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _send_missing_html_page(self) -> None:
        html = f"""<!DOCTYPE html>
<html lang="uk">
<head>
  <meta charset="UTF-8" />
  <title>PolyForge 3D — Не знайдено файл редактора</title>
  <style>
    body {{
      margin: 0; height: 100vh; display: flex; align-items: center; justify-content: center;
      background: #0b0d13; color: #f1f5f9; font-family: system-ui, -apple-system, sans-serif;
    }}
    .card {{
      max-width: 520px; padding: 28px; border-radius: 20px;
      background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.1);
    }}
    code {{
      background: rgba(99, 102, 241, 0.18); color: #a5b4fc; padding: 2px 7px; border-radius: 6px;
    }}
  </style>
</head>
<body>
  <div class="card">
    <h2>Не знайдено <code>html.html</code></h2>
    <p>Покладіть файл редактора <code>html.html</code> (або <code>index.html</code>) у кореневу папку:</p>
    <p><code>{self.root_dir}</code></p>
    <p>Після цього просто оновіть сторінку.</p>
  </div>
</body>
</html>"""
        encoded = html.encode("utf-8")
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format: str, *args) -> None:
        return


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def _popen_hidden(args: list[str]) -> bool:
    popen_kwargs = {
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if sys.platform == "win32":
        popen_kwargs["creationflags"] = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            | getattr(subprocess, "DETACHED_PROCESS", 0)
        )
    try:
        subprocess.Popen(args, **popen_kwargs)
        return True
    except Exception:
        return False


def _set_app_user_model_id() -> None:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PolyForge.3D.Editor.App")
        except Exception:
            pass


def _apply_window_icon_loop(icon_path: str, port: int) -> None:
    if sys.platform != "win32" or not os.path.isfile(icon_path):
        return

    def worker() -> None:
        import ctypes

        user32 = ctypes.windll.user32
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1
        GWL_EXSTYLE = -20
        WS_EX_APPWINDOW = 0x00040000

        hicon = user32.LoadImageW(0, icon_path, IMAGE_ICON, 32, 32, LR_LOADFROMFILE)
        if not hicon:
            return

        EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        target_port_str = f"127.0.0.1:{port}"

        for _ in range(160):
            time.sleep(0.25)

            def callback(hwnd, _lparam):
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length <= 0:
                    return True
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value or ""
                if "PolyForge" in title or target_port_str in title:
                    ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
                    if not (ex_style & WS_EX_APPWINDOW):
                        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style | WS_EX_APPWINDOW)
                    user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon)
                    user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon)
                return True

            user32.EnumWindows(EnumWindowsProc(callback), 0)

    threading.Thread(target=worker, daemon=True).start()


def open_app_window(url: str, icon_path: str, port: int) -> None:
    _set_app_user_model_id()

    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
    ]
    profile_dir = os.path.join(os.environ.get("TEMP", "/tmp"), f"PolyForge3D_AppProfile_{port}")
    shutil.rmtree(profile_dir, ignore_errors=True)

    for exe in candidates:
        if exe and os.path.isfile(exe):
            if _popen_hidden([exe, f"--app={url}", f"--user-data-dir={profile_dir}", "--window-size=1366,860"]):
                _apply_window_icon_loop(icon_path, port)
                return

    for cmd_name in ("msedge", "microsoft-edge", "google-chrome", "chromium"):
        found = shutil.which(cmd_name)
        if found:
            if _popen_hidden([found, f"--app={url}", f"--user-data-dir={profile_dir}", "--window-size=1366,860"]):
                _apply_window_icon_loop(icon_path, port)
                return

    webbrowser.open(url)


def main() -> None:
    hide_console_window()

    root_dir = get_base_dir()
    projects_dir = os.path.join(root_dir, "projects")
    os.makedirs(projects_dir, exist_ok=True)

    icon_path = os.path.join(
        os.environ.get("TEMP", root_dir),
        "polyforge_3d_icon.ico",
    )
    try:
        build_polyforge_icon_ico(icon_path)
    except Exception:
        pass

    start_file = resolve_start_html(root_dir)
    port = find_free_port(5055)
    url = f"http://127.0.0.1:{port}/"

    handler_cls = functools.partial(
        PolyForgeRequestHandler,
        root_dir=root_dir,
        projects_dir=projects_dir,
        start_file=start_file,
        icon_path=icon_path,
    )

    server = ThreadedHTTPServer(("127.0.0.1", port), handler_cls)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    open_app_window(url, icon_path, port)

    try:
        while server_thread.is_alive():
            server_thread.join(timeout=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()