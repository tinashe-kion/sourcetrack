"""Start all of SourceTrack with one command.

    python3 main.py                 set up (first time) and start everything
    python3 main.py --no-browser    same, but do not open the browser
    python3 main.py --reinstall     install the Python and npm packages again

What it does, in order:
  1. Makes a Python 3.10+ virtual environment in .venv and installs the packages
  2. Copies .env.example to .env if you do not have one yet
  3. Starts PostgreSQL (Postgres.app on a Mac) and creates the database, or falls back to SQLite
  4. Installs the frontend packages (npm install) if needed
  5. Starts the backend (8000), the MCP server (8765) and the frontend (5173)
  6. Creates the demo account and uploads the sample documents
  7. Opens the app in your browser. Press Ctrl+C to stop everything.

The first part (until the virtual environment exists) only uses the Python standard library,
so it works with the macOS system Python too.
"""
import hashlib
import os
import platform
import shutil
import signal
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
VENV_PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
REQUIREMENTS = [ROOT / "backend/requirements.txt", ROOT / "agent/requirements.txt"]
EXTRA_PACKAGES = ["mcp>=1.2,<2"]
POSTGRES_APP_BIN = Path("/Applications/Postgres.app/Contents/Versions/latest/bin")

BACKEND_PORT = 8000
MCP_PORT = 8765
FRONTEND_PORT = 5173
APP_URL = f"http://localhost:{FRONTEND_PORT}"

# Test account for trying the app locally. Not a real password for anything.
DEMO_EMAIL = "demo@sourcetrack.app"
DEMO_PASSWORD = "demo-password-2026"


def say(message):
    print(f"\033[1m[sourcetrack]\033[0m {message}", flush=True)


def port_open(port, host="localhost"):
    """True if something is listening on this port (checks IPv4 and IPv6)."""
    try:
        socket.create_connection((host, port), timeout=0.5).close()
        return True
    except OSError:
        return False


# ---------------------------------------------------------------- step 1: Python packages
def find_python():
    """Find a Python that is 3.10 or newer (the backend code needs it)."""
    for name in ["python3.13", "python3.12", "python3.11", "python3.10", "python3", "python"]:
        for path in [shutil.which(name), f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}"]:
            if not path or not Path(path).exists():
                continue
            check = "import sys; print(sys.version_info >= (3, 10))"
            result = subprocess.run([path, "-c", check], capture_output=True, text=True)
            if result.stdout.strip() == "True":
                return path
    return None


def requirements_hash():
    text = "".join(p.read_text() for p in REQUIREMENTS) + "".join(EXTRA_PACKAGES)
    return hashlib.sha256(text.encode()).hexdigest()


def setup_python(reinstall):
    if not VENV_PYTHON.exists():
        python = find_python()
        if python is None:
            sys.exit("Python 3.10 or newer is needed. On a Mac: brew install python@3.12")
        say(f"Creating the virtual environment with {python} ...")
        subprocess.run([python, "-m", "venv", str(VENV)], check=True)

    stamp = VENV / ".sourcetrack-installed"
    if reinstall or not stamp.exists() or stamp.read_text() != requirements_hash():
        say("Installing Python packages (first run takes a minute) ...")
        command = [str(VENV_PYTHON), "-m", "pip", "install", "-q", "--disable-pip-version-check"]
        for req in REQUIREMENTS:
            command += ["-r", str(req)]
        subprocess.run(command + EXTRA_PACKAGES, check=True)
        stamp.write_text(requirements_hash())


# ---------------------------------------------------------------- step 2 and 3: settings and database
def setup_env_file():
    env_file = ROOT / ".env"
    if not env_file.exists():
        shutil.copy(ROOT / ".env.example", env_file)
        say("Made a .env file from .env.example. Put your DeepSeek key in it to use the AI.")


def start_postgres(url):
    """Make sure PostgreSQL is running and the database exists. Returns False if it can't."""
    from sqlalchemy.engine import make_url

    info = make_url(url)
    host, port = info.host or "localhost", info.port or 5432
    if not port_open(port, host):
        if platform.system() == "Darwin" and POSTGRES_APP_BIN.exists():
            say("Starting Postgres.app ...")
            subprocess.run(["open", "-a", "Postgres"])
            for _ in range(30):
                if port_open(port, host):
                    break
                time.sleep(1)
    if not port_open(port, host):
        return False

    import psycopg

    # Create the user and database the first time (Postgres.app lets your Mac user in).
    try:
        with psycopg.connect(host=host, port=port, dbname="postgres", autocommit=True) as conn:
            if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [info.username]).fetchone():
                conn.execute(f"CREATE ROLE \"{info.username}\" LOGIN PASSWORD '{info.password}'")
            if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", [info.database]).fetchone():
                conn.execute(f'CREATE DATABASE "{info.database}" OWNER "{info.username}"')
                say(f"Created the database {info.database}.")
    except psycopg.Error:
        pass  # Not allowed to create things: we just try to use the database as it is.

    try:
        psycopg.connect(url.replace("+psycopg", ""), connect_timeout=3).close()
        return True
    except psycopg.Error as e:
        say(f"Could not log in to PostgreSQL: {e}")
        return False


def choose_database():
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    url = os.getenv("DATABASE_URL", "")
    if url.startswith("postgres") and start_postgres(url):
        say("Database: PostgreSQL")
        return url
    sqlite_url = f"sqlite:///{ROOT / 'backend' / 'dev.db'}"
    say("PostgreSQL is not available, so the app will use SQLite (backend/dev.db) for now.")
    return sqlite_url


# ---------------------------------------------------------------- step 4 and 5: start servers
def setup_frontend(reinstall):
    npm = shutil.which("npm")
    if npm is None:
        sys.exit("Node.js is needed for the frontend. Install it from https://nodejs.org")
    if reinstall or not (ROOT / "frontend" / "node_modules").exists():
        say("Installing frontend packages ...")
        subprocess.run([npm, "install"], cwd=ROOT / "frontend", check=True)
    return npm


def start_all(database_url, npm):
    for port in (BACKEND_PORT, MCP_PORT, FRONTEND_PORT):
        if port_open(port):
            sys.exit(f"Port {port} is already in use. Stop the other program (or old SourceTrack) first.")

    env = {**os.environ, "DATABASE_URL": database_url, "PYTHONUNBUFFERED": "1"}
    python = str(VENV_PYTHON)
    commands = {
        "backend": ([python, "-m", "uvicorn", "app.main:app", "--port", str(BACKEND_PORT), "--reload"], ROOT / "backend"),
        "mcp": ([python, "server.py", "--transport", "sse", "--port", str(MCP_PORT)], ROOT / "mcp-server"),
        "frontend": ([npm, "run", "dev", "--", "--port", str(FRONTEND_PORT), "--strictPort"], ROOT / "frontend"),
    }
    processes = {}
    for name, (command, folder) in commands.items():
        say(f"Starting {name} ...")
        processes[name] = subprocess.Popen(command, cwd=folder, env=env)
    return processes


def wait_for(port, seconds=60):
    for _ in range(seconds * 2):
        if port_open(port):
            return True
        time.sleep(0.5)
    return False


# ---------------------------------------------------------------- step 6: demo data
def seed_demo_data():
    import httpx

    api = f"http://127.0.0.1:{BACKEND_PORT}"
    for _ in range(40):  # the backend may still be creating tables
        try:
            if httpx.get(f"{api}/health", timeout=2).status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.5)
    login = {"email": DEMO_EMAIL, "password": DEMO_PASSWORD}
    response = httpx.post(f"{api}/auth/register", json=login)
    if response.status_code == 409:
        response = httpx.post(f"{api}/auth/login", json=login)
    if response.status_code not in (200, 201):
        say("Could not make the demo account, skipping sample data.")
        return
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    if httpx.get(f"{api}/documents", headers=headers).json():
        return  # already has sources
    for path in sorted((ROOT / "samples").glob("*.md")):
        if path.name == "README.md":
            continue
        with path.open("rb") as f:
            httpx.post(
                f"{api}/documents",
                headers=headers,
                files={"file": (path.name, f, "text/markdown")},
                data={"tags": "nursing, shift-work"},
            )
    say("Uploaded the sample documents to the demo account.")


# ---------------------------------------------------------------- main
def main():
    args = sys.argv[1:]
    reinstall = "--reinstall" in args

    if Path(sys.prefix).resolve() != VENV.resolve():
        # Part 1 runs with any Python. Then we restart this file inside .venv.
        setup_python(reinstall)
        setup_env_file()
        clean_args = [a for a in args if a != "--reinstall"]
        script = str(Path(__file__).resolve())
        os.execv(str(VENV_PYTHON), [str(VENV_PYTHON), script, *clean_args])

    # Part 2 runs inside .venv, so the installed packages can be used.
    database_url = choose_database()
    npm = setup_frontend(reinstall)
    processes = start_all(database_url, npm)
    try:
        if not wait_for(BACKEND_PORT):
            say("The backend did not start. Look at the messages above.")
        seed_demo_data()
        wait_for(FRONTEND_PORT)
    except Exception as e:  # show the problem but keep the servers running
        say(f"Setup step failed: {e}")

    from dotenv import dotenv_values

    key = dotenv_values(ROOT / ".env").get("DEEPSEEK_API_KEY", "")
    print()
    say(f"App:          {APP_URL}")
    say(f"API docs:     http://localhost:{BACKEND_PORT}/docs")
    say(f"MCP server:   http://localhost:{MCP_PORT}/sse")
    say(f"Demo login:   {DEMO_EMAIL} / {DEMO_PASSWORD}")
    if not key or key == "your_deepseek_key_here":
        say("No DeepSeek key yet: add DEEPSEEK_API_KEY to .env, then restart, to use the AI.")
    say("Press Ctrl+C to stop everything.")
    if "--no-browser" not in args:
        webbrowser.open(APP_URL)

    def stop_on_signal(signum, frame):
        raise KeyboardInterrupt  # closing the terminal stops the servers too

    signal.signal(signal.SIGTERM, stop_on_signal)
    try:
        while all(p.poll() is None for p in processes.values()):
            time.sleep(1)
        stopped = [name for name, p in processes.items() if p.poll() is not None]
        say(f"{', '.join(stopped)} stopped, so everything is shutting down.")
    except KeyboardInterrupt:
        print()
        say("Stopping ...")
    finally:
        for p in processes.values():
            if p.poll() is None:
                p.terminate()
        for p in processes.values():
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()


if __name__ == "__main__":
    main()
