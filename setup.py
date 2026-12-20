"""One-time setup for NR Resume Builder, on Windows, macOS or Linux.

    python3 setup.py --person "Full Name" [--person "Second Person"] [--no-shortcut] [--no-open]
    (on Windows: py -3 setup.py --person "Full Name")

It is safe to run again. It:
  1. creates .venv and installs the engine's two libraries (fpdf2, pypdf);
  2. creates a private folder in people/ for each --person that does not have one yet;
  3. puts a "Resume Builder" shortcut on the Desktop (and in the Start menu / Applications);
  4. checks that Claude Code is installed (the app needs it to write resumes);
  5. starts the app and opens it in the browser.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"
VENV = os.path.join(ROOT, ".venv")
VENV_PY = os.path.join(VENV, "Scripts", "python.exe") if IS_WIN else os.path.join(VENV, "bin", "python3")
APP_NAME = "Resume Builder"


def say(msg):
    print(msg, flush=True)


def step_python():
    if sys.version_info < (3, 9):
        sys.exit(f"Python 3.9 or newer is needed (this is {sys.version.split()[0]}).")
    say(f"[ok] Python {sys.version.split()[0]}")


def step_venv():
    if not os.path.isfile(VENV_PY):
        say("[..] Creating .venv")
        subprocess.check_call([sys.executable, "-m", "venv", VENV])
    say("[..] Installing fpdf2 and pypdf into .venv")
    subprocess.check_call([VENV_PY, "-m", "pip", "install", "-q", "--disable-pip-version-check",
                           "-r", os.path.join(ROOT, "requirements.txt")])
    say("[ok] .venv ready")


def person_id(name):
    first = name.strip().split()[0] if name.strip() else "me"
    return re.sub(r"[^a-z0-9_-]", "", first.lower()) or "me"


def step_people(names):
    people = os.path.join(ROOT, "people")
    os.makedirs(people, exist_ok=True)
    existing = [d for d in os.listdir(people) if os.path.isfile(os.path.join(people, d, "profile.json"))]
    if not names and not existing:
        if sys.stdin.isatty():
            n = input("Full name of the person this is for: ").strip()
            names = [n] if n else []
        if not names:
            sys.exit('No people yet. Run again with --person "Full Name".')
    for name in names:
        pid = person_id(name)
        d = os.path.join(people, pid)
        if os.path.isfile(os.path.join(d, "profile.json")):
            say(f"[ok] people/{pid}/ already exists (left as it is)")
            continue
        os.makedirs(d, exist_ok=True)
        for f in ("profile.json", "bullet_bank.json", "candidate_notes.md"):
            with open(os.path.join(ROOT, "templates", f), encoding="utf-8") as fh:
                text = fh.read().replace("FULL NAME", name.strip())
            with open(os.path.join(d, f), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        say(f"[ok] Created people/{pid}/ for {name.strip()} (fill it in on the app's Setup tab)")
    return names or existing


def _ps(script):
    subprocess.check_call(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script])


def step_shortcuts():
    if IS_WIN:
        start, stop = os.path.join(ROOT, "start.cmd"), os.path.join(ROOT, "stop.cmd")
        script = f"""
$w = New-Object -ComObject WScript.Shell
foreach ($dir in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {{
  $a = $w.CreateShortcut((Join-Path $dir '{APP_NAME}.lnk')); $a.TargetPath = '{start}'; $a.WorkingDirectory = '{ROOT}'
  $a.WindowStyle = 7; $a.IconLocation = "$env:SystemRoot\\System32\\imageres.dll,2"; $a.Description = 'Open {APP_NAME}'; $a.Save()
  $b = $w.CreateShortcut((Join-Path $dir 'Stop {APP_NAME}.lnk')); $b.TargetPath = '{stop}'; $b.WorkingDirectory = '{ROOT}'
  $b.WindowStyle = 7; $b.IconLocation = "$env:SystemRoot\\System32\\imageres.dll,93"; $b.Save()
}}
"""
        _ps(script)
        say(f'[ok] "{APP_NAME}" shortcut on the Desktop and in the Start menu')
    elif IS_MAC:
        for f in ("start.command", "stop.command"):
            os.chmod(os.path.join(ROOT, f), 0o755)
        targets = [os.path.expanduser("~/Desktop"), os.path.expanduser("~/Applications")]
        os.makedirs(targets[1], exist_ok=True)
        for folder in targets:
            for label, script in ((APP_NAME, "start.command"), (f"Stop {APP_NAME}", "stop.command")):
                app = os.path.join(folder, label + ".app")
                if os.path.isdir(app):
                    shutil.rmtree(app)
                path = os.path.join(ROOT, script).replace('"', '\\"')
                subprocess.check_call(["osacompile", "-o", app, "-e",
                                       f'do shell script quoted form of "{path}" & " > /dev/null 2>&1"'])
        say(f'[ok] "{APP_NAME}" app on the Desktop and in ~/Applications (Spotlight finds it)')
    else:
        os.chmod(os.path.join(ROOT, "start.command"), 0o755)
        entry = (f"[Desktop Entry]\nType=Application\nName={APP_NAME}\nExec=sh \"{ROOT}/start.command\"\n"
                 "Icon=x-office-document\nTerminal=false\n")
        folders = [os.path.expanduser("~/.local/share/applications")]
        if os.path.isdir(os.path.expanduser("~/Desktop")):
            folders.append(os.path.expanduser("~/Desktop"))
        for folder in folders:
            os.makedirs(folder, exist_ok=True)
            p = os.path.join(folder, "resume-builder.desktop")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(entry)
            os.chmod(p, 0o755)
        say(f'[ok] "{APP_NAME}" launcher in the applications menu and on the Desktop')


def step_claude():
    sys.path.insert(0, ROOT)
    import server  # only reads constants; does not start anything
    exe = server.find_claude()
    if not exe:
        say("[!!] Claude Code was not found. The app needs it to write resumes.\n"
            "     Install it (https://docs.claude.com/en/docs/claude-code/setup), then run `claude` once\n"
            "     in a terminal and sign in. Or set NRRB_CLAUDE to the full path of the claude program.")
        return False
    try:
        v = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        v = "?"
    say(f"[ok] Claude Code {v} at {exe}\n     (it must be signed in once: run `claude` in a terminal if you have never used it)")
    return True


def step_open():
    if IS_WIN:
        subprocess.Popen(["cmd", "/c", os.path.join(ROOT, "start.cmd")], cwd=ROOT)
    else:
        subprocess.Popen(["sh", os.path.join(ROOT, "start.command")], cwd=ROOT)
    say("[ok] Starting the app: http://127.0.0.1:5100")


def main():
    ap = argparse.ArgumentParser(description="Set up NR Resume Builder")
    ap.add_argument("--person", action="append", default=[], help='full name, e.g. --person "Jane Doe" (repeat for more people)')
    ap.add_argument("--no-shortcut", action="store_true", help="do not create desktop shortcuts")
    ap.add_argument("--no-open", action="store_true", help="do not start the app at the end")
    a = ap.parse_args()
    step_python()
    step_venv()
    step_people(a.person)
    if not a.no_shortcut:
        step_shortcuts()
    step_claude()
    if not a.no_open:
        step_open()
    say("\nDone. Open it any time with the \"Resume Builder\" shortcut. Next: fill in each person's Setup tab "
        "(candidate_notes.md, bullet_bank.json, profile.json with at least one Education entry).")


if __name__ == "__main__":
    main()
