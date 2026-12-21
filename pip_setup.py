#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pip_setup.py v3.4 — настройка pip и набор разработчика на Arch Linux
Чёрный фон · красный и жёлтый акценты · логотип python + pip

Пункты меню: 1) установить всё  2) отмена  3) откат  4) проверить
Сначала ставит системные библиотеки (portaudio, espeak-ng),
потом pip-пакеты и выводит цветной итоговый отчёт.
"""

import importlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

VERSION = "3.4"
MARK = "# pip_setup"
HOME = Path.home()
CONF_DIR = HOME / ".config" / "pip"
CONF = CONF_DIR / "pip.conf"
STATE = HOME / ".config" / "pip_setup_state.json"
RC_FILES = [HOME / ".zshrc", HOME / ".bashrc"]
ENV_LINE = "export PIP_BREAK_SYSTEM_PACKAGES=1  " + MARK
WIDTH = 70

# ── палитра: чёрный фон, красный, жёлтый ─────────────────────────────
BG    = "\033[40m"
RED   = "\033[91m"
DRED  = "\033[31m"   # приглушённый красный (рамки, промпт)
YEL   = "\033[93m"   # яркий жёлтый (логотип, успех)
DYEL  = "\033[33m"   # приглушённый жёлтый (меню, подписи)
BOLD  = "\033[1m"
RST   = "\033[0m"

def put(text="", color="", pad=True):
    """Строка на чёрном фоне; паддинг добирает чёрным до ширины WIDTH."""
    s = BG + color + text
    if pad:
        s += " " * max(0, WIDTH - len(text))
    print(s + RST)

def rule(char="─", color=DRED):
    put("  " + char * (WIDTH - 4), color)

# ── пакеты: 26 штук, 6 категорий ─────────────────────────────────────
CATS = [
    ("Базовая разработка", [
        ("rich", "rich"), ("requests", "requests"),
        ("python-dotenv", "dotenv"), ("tqdm", "tqdm"),
    ]),
    ("Качество кода", [
        ("ruff", "ruff"), ("black", "black"), ("mypy", "mypy"),
        ("pytest", "pytest"), ("pre-commit", "pre_commit"),
    ]),
    ("Данные и наука", [
        ("numpy", "numpy"), ("pandas", "pandas"),
        ("matplotlib", "matplotlib"), ("scipy", "scipy"),
    ]),
    ("Веб и API", [
        ("flask", "flask"), ("fastapi", "fastapi"),
        ("uvicorn", "uvicorn"), ("httpx", "httpx"),
    ]),
    ("Интерактивная среда", [
        ("ipython", "IPython"),
    ]),
    ("ИИ и ассистенты", [
        ("gTTS", "gtts"), ("pyttsx3", "pyttsx3"),
        ("SpeechRecognition", "speech_recognition"),
        ("pyaudio", "pyaudio"), ("sounddevice", "sounddevice"),
        ("openai", "openai"), ("langchain", "langchain"),
        ("python-telegram-bot", "telegram"),
    ]),
]
PKGS = [(p, i) for _, lst in CATS for p, i in lst]
TOTAL = len(PKGS)

# ── состояние: конфиг / rc / пакеты ──────────────────────────────────
def config_ok():
    return CONF.exists() and "break-system-packages" in CONF.read_text(encoding="utf-8", errors="ignore")

def rc_ok():
    return any(f.exists() and MARK in f.read_text(encoding="utf-8", errors="ignore") for f in RC_FILES)

def pip_version():
    try:
        out = subprocess.run([sys.executable, "-m", "pip", "--version"],
                             capture_output=True, text=True, timeout=15).stdout
        return " ".join(out.split()[:2]) if out else "не найден"
    except Exception:
        return "не найден"

def importable(imp):
    try:
        importlib.import_module(imp)
        return True
    except Exception:
        return False

def installed_count():
    return sum(1 for _, imp in PKGS if importable(imp))

def save_state(results):
    try:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass

def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return None

# ── настройка pip (idempotent) ───────────────────────────────────────
def write_config():
    CONF_DIR.mkdir(parents=True, exist_ok=True)
    CONF.write_text("[global]\nbreak-system-packages = true\n", encoding="utf-8")

def write_rc():
    for f in RC_FILES:
        text = f.read_text(encoding="utf-8", errors="ignore") if f.exists() else ""
        if MARK not in text:
            if text and not text.endswith("\n"):
                text += "\n"
            f.write_text(text + ENV_LINE + "\n", encoding="utf-8")

def undo_config():
    removed = []
    if CONF.exists():
        try:
            if CONF.read_text(encoding="utf-8", errors="ignore").count("break-system-packages") == 1:
                CONF.unlink()
                removed.append(str(CONF))
            else:
                text = CONF.read_text(encoding="utf-8", errors="ignore").replace(
                    "[global]\nbreak-system-packages = true\n", "")
                CONF.write_text(text, encoding="utf-8")
                removed.append(str(CONF) + " (очищен)")
        except Exception:
            pass
    for f in RC_FILES:
        if f.exists():
            lines = [l for l in f.read_text(encoding="utf-8", errors="ignore").splitlines()
                     if MARK not in l]
            f.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    if STATE.exists():
        STATE.unlink()
    return removed

# ── установка ────────────────────────────────────────────────────────
def pkg_install(name):
    try:
        r = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--user", name,
             "--retries", "2", "--timeout", "15"],
            capture_output=True, text=True, timeout=180)
        return r.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    except Exception:
        return False

# ── системные библиотеки (звук и речь) ───────────────────────────────
SYS_LIBS = [("portaudio", ("pyaudio", "sounddevice")),   # аудио-ввод/вывод
            ("espeak-ng", ("pyttsx3",))]                 # офлайн-синтез речи

def lib_installed(lib):
    try:
        return subprocess.run(["pacman", "-Q", lib],
                              capture_output=True, text=True).returncode == 0
    except Exception:
        return False

def libs_needed():
    """Системные библиотеки для ещё не установленных pip-пакетов."""
    need = []
    for lib, pkgs in SYS_LIBS:
        if any(not importable(imp) for pip_name, imp in PKGS if pip_name in pkgs):
            if not lib_installed(lib):
                need.append(lib)
    return need

def sys_stage():
    """Этап SYS: portaudio и espeak-ng. Ни при каких условиях не падает."""
    need = libs_needed()
    if not need:
        put("  ✔ системные библиотеки уже на месте", YEL)
        return
    put("  для аудио-пакетов нужны системные библиотеки: " + ", ".join(need), DYEL)
    manual = "sudo pacman -S --needed " + " ".join(need)
    if not shutil.which("pacman"):
        put("  ✘ pacman не найден — поставьте вручную:", RED)
        put("    " + manual, RED)
        return
    if ask("установить через pacman?"):
        try:
            r = subprocess.run(["sudo", "pacman", "-S", "--needed", "--noconfirm"] + need,
                               capture_output=True, text=True, timeout=600)
            if r.returncode == 0:
                put("  ✔ системные библиотеки установлены", YEL)
                return
        except Exception:
            pass
    put("  ✘ не удалось — поставьте позже вручную:", RED)
    put("    " + manual, RED)

# ── экраны ───────────────────────────────────────────────────────────
def banner():
    inner = 64
    def bline(content, ccolor=DRED, bcolor=DRED):
        print(BG + bcolor + "  │" + RST
              + BG + ccolor + content.ljust(inner) + RST
              + BG + bcolor + "│" + RST + "  ")
    logo = [
        "        __                        ",
        "    ___/  \\___      ____  ____    ",
        "   /  \\      \\     |  _ \\|  _ \\   ",
        "   \\   \\____  \\    | |_) | |_) |  ",
        "    \\        \\/    |  __/|  __/   ",
        "     \\_______/     |_|   |_|      ",
    ]
    put()
    put("  ┌" + "─" * inner + "┐", DRED)
    for ln in logo:
        bline("  " + ln, YEL, DRED)
    bline("", DYEL, DRED)
    bline("  python + pip · arch linux · v" + VERSION, YEL + BOLD, DRED)
    put("  └" + "─" * inner + "┘", DRED)
    put("  настройка pip и набор разработчика", DYEL)
    put()

def status_line():
    c = "✔" if config_ok() else "✘"
    r = "✔" if rc_ok() else "✘"
    put(f"  {pip_version()} · конфиг {c} · rc {r} · пакеты {installed_count()}/{TOTAL}", DYEL)
    put()

def menu():
    put("  1 — установить всё  (pip + все %d пакетов)" % TOTAL, DYEL)
    put("  2 — отмена / выход     (ничего не менять)", DYEL)
    put("  3 — откатить изменения   (убрать конфиг и переменную)", DYEL)
    put("  4 — проверить состояние   (pip, конфиг, пакеты)", DYEL)
    put()

def ask(prompt, default_yes=True):
    hint = "[Y/n]" if default_yes else "[y/N]"
    try:
        ans = input(BG + DRED + ">>> " + DYEL + prompt + " " + hint + " > " + RST).strip().lower()
    except EOFError:
        return None
    if not ans:
        return default_yes
    return ans in ("y", "yes", "д", "да")

def do_setup():
    had = [(f.exists() and MARK in f.read_text(encoding="utf-8", errors="ignore"))
           for f in RC_FILES]
    write_config()
    write_rc()
    put("  ✔ конфиг pip записан: " + str(CONF), YEL)
    for f, was in zip(RC_FILES, had):
        if was:
            put("  ✔ переменная уже в " + str(f), YEL)
        else:
            put("  ✔ добавлено в " + str(f), YEL)

def report(results):
    """results: {pip_name: bool}. Цветной итоговый отчёт установки."""
    put()
    rule("═", DRED)
    put("  ИТОГИ УСТАНОВКИ", YEL + BOLD)
    rule("═", DRED)
    for cat, items in CATS:
        put("  " + cat, DYEL)
        row, buf = [], []
        for pip_name, _ in items:
            mark = "✔" if results.get(pip_name) else "✘"
            col = YEL if results.get(pip_name) else RED
            buf.append((mark, pip_name, col))
            if len(buf) == 2:
                row = buf; buf = []
                cells = "".join(
                    c + m + " " + n.ljust(24) for m, n, c in row)
                put("    " + cells)
                row = []
        if buf:
            cells = "".join(c + m + " " + n.ljust(24) for m, n, c in buf)
            put("    " + cells)
    ok = sum(1 for v in results.values() if v)
    fail = [n for n, v in results.items() if not v]
    put()
    if not fail:
        put(f"  установлено: {ok}/{TOTAL} · со сбоем: 0", YEL)
        rule("═", DRED)
        put("  ✔ ВСЁ УСТАНОВЛЕНО — среда готова к работе!", YEL + BOLD)
        rule("═", DRED)
    else:
        put(f"  установлено: {ok}/{TOTAL} · со сбоем: {len(fail)}", YEL if ok else RED)
        rule("═", DRED)
        for i in range(0, len(fail), 6):
            chunk = ", ".join(fail[i:i+6])
            put(("  ⚠ НЕ ВСЁ УСТАНОВЛЕНО: " if i == 0 else "    ") + chunk, RED)
        put("    запустите пункт 1 повторно — уже поставленные", DYEL)
        put("    pip пропустит автоматически.", DYEL)
        rule("═", DRED)

def item1():
    if not config_ok():
        put("  pip ещё не настроен — сначала запишем конфиг", DYEL)
        put("  (без этого pip выдаст ошибку PEP 668)", DYEL)
        if ask("настроить сейчас?") is False:
            put(">>> отмена — ничего не изменено", RED)
            return
        do_setup()
    elif not rc_ok():
        do_setup()
    else:
        put("  ✔ конфиг и переменная уже настроены", YEL)
    if ask("установить все %d пакетов?" % TOTAL) is False:
        put(">>> отмена — конфиг сохранён, пакеты не ставились", RED)
        return
    put()
    sys_stage()
    put()
    results = {}
    for n, (pip_name, _) in enumerate(PKGS, 1):
        sys.stdout.write(BG + DYEL + f"  [{n:2d}/{TOTAL}] {pip_name} ... " + RST)
        sys.stdout.flush()
        ok = pkg_install(pip_name)
        results[pip_name] = ok
        print((BG + YEL + "OK" if ok else BG + RED + "FAIL") + RST)
    save_state(results)
    report(results)

def item3():
    if not (config_ok() or rc_ok() or STATE.exists()):
        put(">>> откат не нужен — ничего не настроено", DYEL)
        return
    if ask("убрать конфиг pip и переменную?") is False:
        put(">>> отмена", RED)
        return
    removed = undo_config()
    for r in removed:
        put("  ✘ убрано: " + r, RED)
    put("  ✔ откат завершён", YEL)

def item4():
    put()
    rule("═", DRED)
    put("  СОСТОЯНИЕ СИСТЕМЫ", YEL + BOLD)
    rule("═", DRED)
    c = "✔ настроен" if config_ok() else "✘ не настроен"
    r = "✔ есть" if rc_ok() else "✘ нет"
    put(f"  pip: {pip_version()}", DYEL)
    put(f"  конфиг break-system-packages: {c}", YEL if config_ok() else RED)
    put(f"  переменная в rc-файлах:       {r}", YEL if rc_ok() else RED)
    put(f"  пакеты установлено: {installed_count()}/{TOTAL}", DYEL)
    if not config_ok():
        put("  подсказка: запустите пункт 1 — настроит pip и поставит пакеты", DYEL)
        rule("═", DRED)
        return
    ok_n = 0
    for cat, items in CATS:
        put("  " + cat, DYEL)
        buf = []
        for _, imp in items:
            good = importable(imp)
            ok_n += good
            buf.append(("✔" if good else "✘", imp.split(".")[0].split("_")[0],
                        YEL if good else RED))
            if len(buf) == 2:
                put("    " + "".join(c + m + " " + n.ljust(24) for m, n, c in buf))
                buf = []
        if buf:
            put("    " + "".join(c + m + " " + n.ljust(24) for m, n, c in buf))
    put()
    if ok_n == TOTAL:
        put(f"  установлено: {ok_n}/{TOTAL} · со сбоем: 0", YEL)
        rule("═", DRED)
        put("  ✔ ВСЁ УСТАНОВЛЕНО — среда готова к работе!", YEL + BOLD)
    else:
        put(f"  установлено: {ok_n}/{TOTAL} · не хватает: {TOTAL - ok_n}", YEL if ok_n else RED)
        rule("═", DRED)
        put("  ⚠ запустите пункт 1 повторно — pip поставит недостающее", RED)
    rule("═", DRED)

def main_menu():
    banner()
    while True:
        status_line()
        menu()
        try:
            ch = input(BG + DRED + ">>> выбор > " + RST).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print(BG + DRED + ">>> ~ >" + RST)
            return 0
        if ch in ("1", "all", "i"):
            item1()
            input(BG + DYEL + ">>> Enter — вернуться в меню > " + RST)
            banner()
        elif ch in ("2", "q", "quit", "exit"):
            print(BG + DRED + ">>> ~ >" + RST)
            return 0
        elif ch in ("3", "undo", "u"):
            item3()
            input(BG + DYEL + ">>> Enter — вернуться в меню > " + RST)
            banner()
        elif ch in ("4", "check", "v"):
            item4()
            input(BG + DYEL + ">>> Enter — вернуться в меню > " + RST)
            banner()
        else:
            put("  ? нет такого пункта — выберите 1-4", RED)

def main():
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        return main_menu()
    cmd = argv[0].lower()
    if cmd == "all":
        item1()
        return 0
    if cmd == "undo":
        item3()
        return 0
    if cmd == "check":
        item4()
        return 0
    put(f"  ? неизвестная команда: {cmd}", RED)
    return 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(BG + DRED + ">>> ~ >" + RST)
        sys.exit(0)
