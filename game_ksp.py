#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GAME_KSP.PY — установка и запуск Kerbal Space Program на Arch Linux + i3.
Версия 4.2 • Для Intel-встройки (UHD 600): Mesa + Vulkan, запуск через OpenGL.
"""

import os
import shutil
import subprocess
import sys

VERSION = "4.2"

# ---------- цвета ----------
RESET  = "\033[0m"
PURPLE = "\033[95m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"

# возможные места установки игры (AUR-пакет ksp и локальная установка)
GAME_BIN_CANDIDATES = [
    os.path.expanduser("~/.local/share/KSP/KSP.x86_64"),
    "/opt/ksp/KSP.x86_64",
    "/usr/share/ksp/KSP.x86_64",
]

BANNER = r"""
              /\
             /  \
            | () |
            |    |
            |    |
             \  /
              \/
   """ + PURPLE + BOLD + """GAME_KSP.PY v""" + VERSION + RESET + """
   Kerbal Space Program • Arch Linux + i3
"""


# ---------- вывод ----------
def ok(text):    print(GREEN  + "[+] " + text + RESET)
def warn(text):  print(YELLOW + "[!] " + text + RESET)
def err(text):   print(RED    + "[x] " + text + RESET)
def info(text):  print(CYAN   + "    " + text + RESET)


def setup_utf8():
    """Русский текст не должен ломаться даже в «кривом» терминале."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def check_locale():
    lang = os.environ.get("LANG", "")
    if "utf-8" not in lang.lower() and "utf8" not in lang.lower():
        warn("локаль не UTF-8: " + (lang or "не задана"))
        info("если увидишь кракозябры, выполни: sudo localectl set-locale LANG=ru_RU.UTF-8")


# ---------- информация об игре и железе ----------
def game_installed():
    return any(os.path.isfile(p) for p in GAME_BIN_CANDIDATES)


def find_game_bin():
    for p in GAME_BIN_CANDIDATES:
        if os.path.isfile(p):
            return p
    return None


def cpu_model():
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return "не определён"


def ram_gb():
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal"):
                    return int(line.split()[1]) // (1024 * 1024)
    except (OSError, ValueError):
        pass
    return 0


def disk_free_gb():
    try:
        return int(shutil.disk_usage(os.path.expanduser("~")).free / (1024 ** 3))
    except OSError:
        return 0


def gpu_name():
    try:
        out = subprocess.run(["lspci"], capture_output=True, text=True, timeout=10)
        for line in out.stdout.splitlines():
            if "VGA" in line or "Display" in line:
                return line.split(":", 2)[-1].strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "не определена"


def check_hardware():
    """Показывает сводку железа и честно предупреждает о слабых местах."""
    cpu = cpu_model()
    low_cpu = any(w in cpu.lower() for w in ("celeron", "pentium", "atom"))
    print()
    info("CPU: " + cpu)
    info("RAM: " + str(ram_gb()) + " ГБ")
    info("GPU: " + gpu_name())
    info("Свободно на диске: " + str(disk_free_gb()) + " ГБ")
    if ram_gb() == 0:
        warn("RAM не удалось определить — проверь сам (нужно 4+ ГБ)")
    elif ram_gb() < 4:
        warn("RAM меньше 4 ГБ — игра может не запуститься")
    else:
        ok("RAM — достаточно (нужно 4+ ГБ)")
    if disk_free_gb() == 0:
        warn("свободное место не удалось определить — проверь сам (нужно ~15 ГБ)")
    elif disk_free_gb() < 15:
        warn("свободного места меньше 15 ГБ — может не хватить")
    else:
        ok("место на диске — достаточно (нужно ~15 ГБ)")
    if low_cpu:
        warn("слабый процессор (" + cpu + "): игра пойдёт, но на низких настройках, ~15–30 FPS")
        info("совет: в игре выстави Minimal quality и низкое разрешение")


# ---------- установка ----------
def have_pacman():
    return shutil.which("pacman") is not None


def have_aur_helper():
    return shutil.which("yay") or shutil.which("paru")


def install():
    print(BANNER)
    print(BOLD + "УСТАНОВКА (зависимости + игра)" + RESET)
    check_hardware()
    print()

    # шаг 1: зависимости для Intel-встройки
    print(BOLD + "» Этап 1/3: зависимости (mesa, vulkan-intel)" + RESET)
    if not have_pacman():
        err("pacman не найден — это не Arch Linux?")
        return
    cmd = ["sudo", "pacman", "-S", "--needed", "--noconfirm", "mesa", "vulkan-intel"]
    info("> " + " ".join(cmd))
    r = subprocess.run(cmd)
    if r.returncode != 0:
        err("не удалось установить зависимости (пароль или сеть?)")
        return
    ok("зависимости установлены")

    # шаг 2: AUR-помощник
    print()
    print(BOLD + "» Этап 2/3: AUR-помощник" + RESET)
    helper = have_aur_helper()
    if helper:
        ok("найден AUR-помощник: " + os.path.basename(helper))
    else:
        warn("AUR-помощник (yay) не найден")
        info("установи его вручную командами ниже, затем запусти скрипт снова:")
        print(CYAN + "    sudo pacman -S --needed git base-devel" + RESET)
        print(CYAN + "    git clone https://aur.archlinux.org/yay.git && cd yay && makepkg -si" + RESET)
        return

    # шаг 3: сборка KSP из AUR
    print()
    print(BOLD + "» Этап 3/3: сборка KSP из AUR (займёт несколько минут)" + RESET)
    info("> " + os.path.basename(helper) + " -S ksp")
    r = subprocess.run([helper, "-S", "--noconfirm", "ksp"])
    if r.returncode != 0:
        err("сборка не удалась. Возможные причины:")
        info("• нет файла игры или ключа — пакет спросит их при сборке")
        info("• нет доступа к AUR — проверь сеть")
        return
    if game_installed():
        print()
        print(GREEN + BOLD + "┌─────────────────────────────────────────────────────┐" + RESET)
        print(GREEN + "│  УСТАНОВКА ЗАВЕРШЕНА УСПЕШНО!                       │" + RESET)
        print(GREEN + "│  KSP установлена и готова к запуску.                │" + RESET)
        print(GREEN + "│  Теперь выбери пункт [2] ИГРАТЬ.                    │" + RESET)
        print(GREEN + BOLD + "└─────────────────────────────────────────────────────┘" + RESET)
    else:
        warn("пакет собран, но файл игры не найден по стандартным путям")
        info("если ставил в другое место, скажи мне путь — добавлю в скрипт")


# ---------- запуск ----------
def play():
    print(BANNER)
    if not game_installed():
        warn("KSP ещё не установлена — сначала выбери пункт [1] УСТАНОВИТЬ")
        return
    bin_path = find_game_bin()
    ok("KSP установлена: " + bin_path)
    info("запуск с фиксом под Intel: MESA_GL_VERSION_OVERRIDE=4.6 -force-glcore")
    print()
    env = os.environ.copy()
    env["MESA_GL_VERSION_OVERRIDE"] = "4.6"
    env["LC_ALL"] = "C"
    try:
        subprocess.run([bin_path, "-force-glcore"], env=env, cwd=os.path.dirname(bin_path))
        ok("игра завершилась")
    except FileNotFoundError:
        err("файл игры найден, но не запускается — возможно, нет прав на выполнение")
        info("попробуй: chmod +x " + bin_path)
    except KeyboardInterrupt:
        print()
        warn("игра остановлена")


# ---------- меню ----------
def draw_menu():
    """Меню рисуется одним блоком — баннер, статус, пункты, промпт."""
    print(BANNER)
    check_locale()
    print()
    if game_installed():
        print(GREEN + "СТАТУС: [✔] KSP УСТАНОВЛЕНА — МОЖНО ИГРАТЬ (пункт 2)" + RESET)
    else:
        print(YELLOW + "СТАТУС: [ ] KSP НЕ УСТАНОВЛЕНА — НАЧНИ С ПУНКТА 1" + RESET)
    print()
    print("  [1] " + BOLD + "Установить" + RESET)
    print("  [2] " + BOLD + "Играть" + RESET)
    print("  [0] " + BOLD + "Закрыть" + RESET)
    print()


def menu():
    setup_utf8()
    while True:
        draw_menu()
        try:
            choice = input(PURPLE + BOLD + "Выбери пункт: " + RESET).strip()
        except (KeyboardInterrupt, EOFError):
            print()
            warn("выход. Пока!")
            break
        if choice == "1":
            install()
            input(CYAN + "\nНажми Enter, чтобы вернуться в меню…" + RESET)
        elif choice == "2":
            play()
            if game_installed():
                input(CYAN + "\nНажми Enter, чтобы вернуться в меню…" + RESET)
        elif choice == "0":
            print(GREEN + "Пока! 🚀" + RESET)
            break
        else:
            warn("Неизвестный пункт: «" + choice + "» — введи 1, 2 или 0")
            input(CYAN + "Нажми Enter…" + RESET)


if __name__ == "__main__":
    menu()
