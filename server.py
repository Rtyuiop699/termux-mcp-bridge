import os
import platform
import shutil
import tempfile
from pathlib import Path

from fastmcp import FastMCP
TOKEN = os.environ.get("MCP_TOKEN", "super28")

mcp = FastMCP("Termux MCP Bridge")

from datetime import datetime
from fastmcp.server.middleware import Middleware


class LogMiddleware(Middleware):
    async def on_message(self, context, call_next):
        t = datetime.now().strftime("%H:%M:%S")
        name = getattr(context.message, "name", "")
        print(f"[{t}] REQUEST: {context.method} {name}", flush=True)
        try:
            result = await call_next(context)
            print(f"[{t}] OK: {context.method} {name}", flush=True)
            return result
        except Exception as e:
            print(f"[{t}] ERROR: {context.method} {name} -> {type(e).__name__}: {e}", flush=True)
            raise


mcp.add_middleware(LogMiddleware())


HOME = Path.home().resolve()
SHARED = (HOME / "storage/shared").resolve()
CODEASSIST = Path(
    "/storage/emulated/0/Android/data/com.tyron.code/files/codeassist/projects"
).resolve()

ALLOWED_ROOTS = [HOME, SHARED, CODEASSIST]

MAX_READ_SIZE = 2 * 1024 * 1024
MAX_SEARCH_FILE_SIZE = 512 * 1024

SKIP_DIRS = {
    ".git", ".gradle", ".venv", "__pycache__",
    "node_modules", "build", ".idea"
}


def safe_path(raw_path: str) -> Path:
    """Resolve a path and ensure it remains inside an allowed root."""
    path = Path(raw_path).expanduser()

    if not path.is_absolute():
        path = HOME / path

    resolved = path.resolve(strict=False)

    for root in ALLOWED_ROOTS:
        try:
            resolved.relative_to(root)
            return resolved
        except ValueError:
            continue

    raise ValueError("Access denied: path is outside allowed directories")


@mcp.tool()
def system_info() -> dict:
    """عرض معلومات الهاتف وبيئة Termux ومساحة التخزين."""
    disk = shutil.disk_usage(HOME)

    return {
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "home": str(HOME),
        "prefix": os.environ.get("PREFIX", ""),
        "free_storage_gb": round(disk.free / (1024 ** 3), 2),
        "allowed_roots": [str(p) for p in ALLOWED_ROOTS],
    }


@mcp.tool()
def list_directory(path: str = "~") -> list:
    """عرض محتويات مجلد مسموح."""
    directory = safe_path(path)

    if not directory.is_dir():
        raise ValueError("Directory does not exist")

    results = []

    for item in sorted(directory.iterdir(), key=lambda p: p.name.lower()):
        results.append({
            "name": item.name,
            "path": str(item),
            "type": "directory" if item.is_dir() else "file",
            "size": item.stat().st_size if item.is_file() else None,
        })

    return results


@mcp.tool()
def read_file(path: str) -> str:
    """قراءة ملف نصي بحد أقصى 2 ميجابايت."""
    file_path = safe_path(path)

    if not file_path.is_file():
        raise ValueError("File does not exist")

    if file_path.stat().st_size > MAX_READ_SIZE:
        raise ValueError("File exceeds the 2 MB read limit")

    return file_path.read_text(encoding="utf-8")


@mcp.tool()
def write_file(path: str, content: str, overwrite: bool = False) -> str:
    """إنشاء ملف أو تعديله. يتطلب overwrite=true لاستبدال ملف موجود."""
    file_path = safe_path(path)

    file_path.parent.mkdir(parents=True, exist_ok=True)

    if file_path.exists() and not overwrite:
        raise ValueError("File already exists. Set overwrite=true to replace it")

    if file_path.exists() and not file_path.is_file():
        raise ValueError("Target is not a regular file")

    if len(content.encode("utf-8")) > MAX_READ_SIZE:
        raise ValueError("Content exceeds the 2 MB write limit")

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=file_path.parent,
            prefix=".mcp_tmp_",
            delete=False
        ) as temp:
            temp.write(content)
            temp_path = Path(temp.name)

        os.replace(temp_path, file_path)
        return f"File saved successfully: {file_path}"

    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()


@mcp.tool()
def delete_file(path: str, confirm: bool = False) -> str:
    """حذف ملف فقط. يجب إرسال confirm=true لتأكيد الحذف."""
    if confirm is not True:
        raise ValueError("Deletion requires confirm=true")

    file_path = safe_path(path)

    if not file_path.is_file():
        raise ValueError("File does not exist or is not a regular file")

    file_path.unlink()
    return f"File deleted: {file_path}"


@mcp.tool()
def search_files(
    query: str,
    path: str = "~",
    max_results: int = 50
) -> list:
    """البحث عن نص داخل الملفات النصية ضمن مجلد مسموح."""
    if not query:
        raise ValueError("Search query cannot be empty")

    if not 1 <= max_results <= 200:
        raise ValueError("max_results must be between 1 and 200")

    root = safe_path(path)

    if not root.is_dir():
        raise ValueError("Search path must be a directory")

    results = []

    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [
            d for d in dirs
            if d not in SKIP_DIRS
            and not (Path(current) / d).is_symlink()
        ]

        for filename in files:
            file_path = Path(current) / filename

            try:
                file_path = safe_path(str(file_path))

                if not file_path.is_file():
                    continue

                if file_path.stat().st_size > MAX_SEARCH_FILE_SIZE:
                    continue

                with file_path.open("r", encoding="utf-8") as f:
                    for line_number, line in enumerate(f, 1):
                        if query.casefold() in line.casefold():
                            results.append({
                                "file": str(file_path),
                                "line": line_number,
                                "text": line.strip()[:500],
                            })

                            if len(results) >= max_results:
                                return results

            except (UnicodeDecodeError, PermissionError, OSError, ValueError):
                continue

    return results


import subprocess
import shlex
ALLOWED_COMMANDS = {"git", "pkg", "pip", "gradle", "mkdir"}
@mcp.tool()
def run_command(command: str, cwd: str = "~", timeout: int = 120) -> dict:
    parts = shlex.split(command)
    if parts[0] not in ALLOWED_COMMANDS:
        raise ValueError("Not allowed: " + parts[0])
    import subprocess as sp
    r = sp.run(parts, cwd=str(safe_path(cwd)), capture_output=True, text=True, timeout=timeout)
    return {"stdout": r.stdout[-8000:], "stderr": r.stderr[-8000:], "returncode": r.returncode}


@mcp.tool()
def create_directory(path: str) -> str:
    """Create a directory and all parent directories inside allowed roots."""
    dir_path = safe_path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return f"Directory created: {dir_path}"

if __name__ == "__main__":
    print("Starting Termux MCP Bridge...")
    print("Allowed directories:")
    for root in ALLOWED_ROOTS:
        print(" -", root)

    import uvicorn

    app = mcp.http_app(
        path="/mcp",
        transport="streamable-http",
        stateless_http=True
    )

    print(f"MCP endpoint: http://127.0.0.1:8765/{TOKEN}/mcp")

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8765,
        log_level="info"
    )
