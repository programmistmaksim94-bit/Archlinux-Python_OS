#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# aur_setup.py v2.0 - yay + пакеты AUR для Arch Linux
# Стиль: Pure Black / красный + жёлтый / i3wm
# Официальный сценарий: sudo pacman -S --needed git base-devel
#                       git clone https://aur.archlinux.org/yay.git
#                       makepkg -si

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

VERSION = "2.0"
STATE_DIR = os.path.expanduser("~/.config/aur_setup")
STATE_FILE = os.path.join(STATE_DIR, "state.json")

PACKAGES = ["google-chrome", "brave-bin", "discord", "visual-studio-code-bin"]
YAY_URL = "https://aur.archlinux.org/yay.git"

R = "\033[1;31m"   # красный
Y = "\033[1;33m"   # жёлтый
W = "\033[1;37m"   # белый
D = "\033[2m"      # тусклый
X = "\033[0m"      # сброс

LA = [" █████╗ ", "██╔══██╗", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"]
LU = ["██╗   ██╗", "██║   ██║", "██║   ██║", "██║   ██║", "╚██████╔╝", " ╚═════╝ "]
LR = ["██████╗ ", "██╔══██╗", "██████╔╝", "██╔══██╗", "██║  ██║", "╚═╝  ╚═╝"]
LY = ["██╗   ██╗ ", " ╚██╗ ██╔╝", "  ╚████╔╝ ", "   ╚██╔╝  ", "    ██║   ", "    ╚═╝   "]


def say(m):
    print("  " + W + m + X)


def dim(m):
    print("  " + D + m + X)


def good(m):
    print("  " + Y + m + X)


def fail(m):
    print("  " + R + m + X)


def hint(m):
    print("  " + R + "подсказка: " + m + X)


def banner():
    left = [LA[i] + LU[i] + LR[i] for i in range(6)]
    right = [LY[i] + LA[i] + LY[i] for i in range(6)]
    raw = [left[i] + "  " + right[i] for i in range(6)]
    wdt = max(len(s) for s in raw)
    top = "  ╔" + "═" * (wdt + 2) + "╗"
    bot = "  ╚" + "═" * (wdt + 2) + "╝"
    print()
    print(R + top + X)
    for i in range(6):
        print(R + "  ║ " + X + R + left[i] + X + "  " + Y + right[i] + X + R + " ║" + X)
    t1 = "AUR · YAY · PYTHON"
    t2 = "v" + VERSION + " · Pure Black"
    for t in (t1, t2):
        pad = (wdt - len(t)) // 2
        pad_r = wdt - len(t) - pad
        print(R + "  ║ " + X + " " * pad + D + t + X + " " * pad_r + R + " ║" + X)
    print(R + bot + X)


def have(name):
    return shutil.which(name) is not None


def sh(cmd, timeout=2400, cwd=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except FileNotFoundError:
        return 127, "команда не найдена: " + cmd[0]
    except subprocess.TimeoutExpired:
        return 124, "превышено время ожидания команды"
    except OSError as e:
        return 126, "ошибка запуска: " + str(e)


def state_load():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def state_save(d):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def pkg_installed(pkg):
    rc, _ = sh(["pacman", "-Q", pkg], timeout=30)
    return rc == 0


def helper():
    if have("paru"):
        return "paru"
    if have("yay"):
        return "yay"
    return None


def ask(q, default_yes=True):
    suf = "[Y/n]" if default_yes else "[y/N]"
    a = input("  " + q + " " + Y + suf + X + " ").strip().lower()
    if not a:
        return default_yes
    return a in ("y", "yes", "д", "да")


def install_yay():
    h = helper()
    if h:
        rc, out = sh([h, "--version"], timeout=30)
        ver = (out.strip().splitlines() or [""])[0]
        good("✔ хелпер уже установлен: %s %s" % (h, ver))
        st = state_load()
        st["yay"] = h
        state_save(st)
        return True
    if not have("pacman"):
        fail("✘ pacman не найден — похоже, это не Arch Linux")
        return False
    print()
    say("ШАГ 1/3 · зависимости сборки (git, base-devel)")
    missing = [p for p in ("git", "base-devel") if not pkg_installed(p)]
    if missing:
        say("не хватает: " + ", ".join(missing))
        if not ask("поставить через pacman?"):
            fail("✘ установка зависимостей отклонена")
            hint("sudo pacman -S --needed git base-devel")
            return False
        rc, out = sh(["sudo", "pacman", "-S", "--needed", "--noconfirm"] + missing)
        if rc != 0:
            fail("✘ pacman не смог установить зависимости (код %d)" % rc)
            hint("sudo pacman -S --needed git base-devel")
            return False
        good("✔ зависимости сборки установлены")
    else:
        good("✔ git и base-devel уже на месте")
    print()
    say("ШАГ 2/3 · сборка yay из AUR")
    dim("  git clone --depth 1 " + YAY_URL)
    tmp = tempfile.mkdtemp(prefix="aur_setup_yay_")
    try:
        rc, out = sh(["git", "clone", "--depth", "1", YAY_URL, tmp], timeout=600)
        if rc != 0:
            fail("✘ не удалось склонировать репозиторий yay (код %d)" % rc)
            return False
        good("✔ репозиторий склонирован")
        dim("  makepkg -si --noconfirm · сборка может занять несколько минут")
        rc, out = sh(["makepkg", "-si", "--noconfirm"], timeout=3600, cwd=tmp)
        h2 = helper()
        if rc != 0 or not h2:
            fail("✘ yay не собрался или не появился в системе (код %d)" % rc)
            hint("повтори вручную: cd %s && makepkg -si" % tmp)
            return False
        rc, out = sh([h2, "--version"], timeout=30)
        ver = (out.strip().splitlines() or [""])[0]
        good("✔ установлен: %s %s" % (h2, ver))
        st = state_load()
        st["yay"] = h2
        st["built_at"] = time.strftime("%Y-%m-%d %H:%M")
        state_save(st)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def install_packages():
    h = helper()
    if not h:
        fail("✘ хелпер AUR не найден — сначала установи yay (пункт 1)")
        return False
    if not have("pacman"):
        fail("✘ pacman не найден — похоже, это не Arch Linux")
        return False
    todo = [p for p in PACKAGES if not pkg_installed(p)]
    if not todo:
        good("✔ все пакеты уже установлены: " + ", ".join(PACKAGES))
        return True
    print()
    say("к установке: " + ", ".join(todo))
    if not ask("установить %d пакетов?" % len(todo)):
        fail("✘ установка отклонена")
        return False
    print()
    results = {}
    for i, pkg in enumerate(todo, 1):
        sys.stdout.write("  [%d/%d] %-26s " % (i, len(todo), pkg))
        sys.stdout.flush()
        rc, out = sh([h, "-S", "--needed", "--noconfirm", pkg], timeout=3600)
        if rc == 0:
            results[pkg] = True
            print(Y + "OK" + X)
        else:
            results[pkg] = False
            print(R + "FAIL" + X)
            lines = [l for l in (out or "").strip().splitlines() if l.strip()]
            if lines:
                print(R + "        " + lines[-1][-72:] + X)
    st = state_load()
    got = st.get("packages", [])
    for p, okk in results.items():
        if okk and p not in got:
            got.append(p)
    st["packages"] = got
    st["helper"] = h
    state_save(st)
    print()
    print("  " + W + "ИТОГИ УСТАНОВКИ" + X)
    for p in PACKAGES:
        if p in results:
            mark = (Y + "✔ OK  " + X) if results[p] else (R + "✘ FAIL" + X)
        else:
            mark = Y + "✔ OK  " + X
        print("   %s %s" % (mark, p))
    print()
    done = sum(1 for v in results.values() if v)
    if done == len(todo):
        good("%d/%d — ВСЁ УСТАНОВЛЕНО" % (done, len(todo)))
        return True
    bad = [p for p, v in results.items() if not v]
    fail("НЕ ВСЁ УСТАНОВЛЕНО: " + ", ".join(bad))
    hint("запусти пункт 2 ещё раз — готовые пакеты пропустятся сами")
    return False


def install_all():
    print()
    say("режим: УСТАНОВИТЬ ВСЁ (yay + пакеты AUR)")
    if not install_yay():
        fail("установка прервана на этапе yay")
        return False
    if not install_packages():
        fail("установка прервана на этапе пакетов")
        return False
    print()
    good("УСТАНОВКА ЗАВЕРШЕНА — yay и все пакеты AUR на месте")
    return True


def check_state():
    print()
    print("  " + W + "СОСТОЯНИЕ СИСТЕМЫ" + X)
    if not have("pacman"):
        fail("✘ pacman: не найден (не Arch Linux?)")
    else:
        good("✔ pacman: на месте")
    h = helper()
    if h:
        rc, out = sh([h, "--version"], timeout=30)
        ver = (out.strip().splitlines() or [""])[0]
        good("✔ хелпер AUR: %s %s" % (h, ver))
    else:
        fail("✘ хелпер AUR: не установлен")
    for p in PACKAGES:
        if pkg_installed(p):
            print("   " + Y + "✔" + X + " " + p)
        else:
            print("   " + R + "✘" + X + " " + p)
    st = state_load()
    if st:
        dim("  состояние: " + json.dumps(st, ensure_ascii=False))
    else:
        dim("  состояние: чисто")
    return True


def rollback():
    if not have("pacman"):
        fail("✘ pacman не найден — откат невозможен")
        return False
    targets = [p for p in PACKAGES if pkg_installed(p)]
    h = helper()
    if h and pkg_installed(h):
        targets.append(h)
    if not targets:
        dim("  удалять нечего — установленных пакетов нет")
        state_save({})
        return True
    print()
    say("будет удалено: " + ", ".join(targets))
    if not ask("удалить пакеты и их зависимости?", default_yes=False):
        fail("✘ откат отменён")
        return False
    fails = []
    for t in targets:
        sys.stdout.write("  удаление %-26s " % t)
        sys.stdout.flush()
        rc, out = sh(["sudo", "pacman", "-Rns", "--noconfirm", t], timeout=600)
        if rc == 0:
            print(Y + "OK" + X)
        else:
            print(R + "FAIL" + X)
            fails.append(t)
    state_save({})
    print()
    if fails:
        fail("не удалось удалить: " + ", ".join(fails))
        hint("sudo pacman -Rns " + " ".join(fails))
        return False
    good("откат завершён, состояние очищено")
    return True


def show_menu():
    print()
    print("  " + R + "──────────────────────────────────────────" + X)
    for num, text in [
        ("1", "Установить yay (хелпер AUR)"),
        ("2", "Установить пакеты AUR"),
        ("3", "Установить всё (yay + пакеты)"),
        ("4", "Проверка состояния"),
        ("5", "Откат (удалить установленное)"),
    ]:
        print("   " + Y + num + X + " · " + text)
    print("   " + Y + "q" + X + " · выход")
    print("  " + R + "──────────────────────────────────────────" + X)


def main(argv):
    if len(argv) > 1 and argv[1] in ("--version",):
        print("aur_setup.py v" + VERSION)
        return 0
    banner()
    if len(argv) > 1 and argv[1] in ("check", "--check"):
        check_state()
        print(D + ">>> ~ > " + X)
        return 0
    actions = {
        "1": install_yay,
        "2": install_packages,
        "3": install_all,
        "4": check_state,
        "5": rollback,
    }
    while True:
        show_menu()
        try:
            c = input("  Выбор " + Y + "[1-5, q]" + X + " ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            break
        if c in ("q", "quit", "exit", ""):
            break
        act = actions.get(c)
        if act is None:
            fail("нет такого пункта: " + c)
            continue
        try:
            act()
        except KeyboardInterrupt:
            print()
            fail("прервано пользователем")
        except Exception as e:
            fail("сбой: " + str(e))
            hint("запусти пункт ещё раз или напиши автору с выводом ошибки")
    print()
    print(D + ">>> ~ > " + X)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
