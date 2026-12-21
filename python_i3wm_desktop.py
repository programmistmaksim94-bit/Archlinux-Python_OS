#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arch + i3 · python — установщик рабочего окружения (версия 2.10).

Скрипт готовит Arch Linux с окружением i3wm и терминалом gnome-terminal:
zsh, vim, ranger, i3blocks, экран входа ly и драйверы Intel.

  Установка:  sudo python3 python_i3wm_desktop.py --theme pureblack
  Проверка:   python3 python_i3wm_desktop.py --check
  Справка:    python3 python_i3wm_desktop.py --help
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

VERSION = "2.10"
SCRIPT_NAME = "python_i3wm_desktop.py"

# ------------------------------------------------------------------ палитры

THEME_ORDER = ["pureblack", "gruvbox", "nord", "dracula", "tokyonight"]

THEMES = {
    "pureblack": dict(
        NAME="Pure Black", BG="#000000", BG2="#1a1a1a", FG="#e8e8e8",
        DIM="#4d4d4d", ACCENT="#FFD43B", BLUE="#1793D1", GREEN="#A9DC76",
        RED="#FF6C6B", CYAN="#66CCCC", MAGENTA="#C39AC9", SEL="#3a3f4b",
        WHITE="#ffffff",
        C1="#1a1a1a", C2="#FF6C6B", C3="#A9DC76", C4="#FFD43B",
        C5="#6699CC", C6="#C39AC9", C7="#66CCCC", C8="#e8e8e8",
        C9="#4d4d4d", C10="#FF6C6B", C11="#A9DC76", C12="#FFD43B",
        C13="#6699CC", C14="#C39AC9", C15="#66CCCC", C16="#ffffff",
    ),
    "gruvbox": dict(
        NAME="Gruvbox", BG="#282828", BG2="#3c3836", FG="#ebdbb2",
        DIM="#928374", ACCENT="#fabd2f", BLUE="#83a598", GREEN="#b8bb26",
        RED="#fb4934", CYAN="#8ec07c", MAGENTA="#d3869b", SEL="#504945",
        WHITE="#fbf1c7",
        C1="#3c3836", C2="#fb4934", C3="#b8bb26", C4="#fabd2f",
        C5="#83a598", C6="#d3869b", C7="#8ec07c", C8="#ebdbb2",
        C9="#928374", C10="#fb4934", C11="#b8bb26", C12="#fabd2f",
        C13="#83a598", C14="#d3869b", C15="#8ec07c", C16="#fbf1c7",
    ),
    "nord": dict(
        NAME="Nord", BG="#2E3440", BG2="#3B4252", FG="#ECEFF4",
        DIM="#7B88A1", ACCENT="#88C0D0", BLUE="#81A1C1", GREEN="#A3BE8C",
        RED="#BF616A", CYAN="#8FBCBB", MAGENTA="#B48EAD", SEL="#434C5E",
        WHITE="#ECEFF4",
        C1="#3B4252", C2="#BF616A", C3="#A3BE8C", C4="#EBCB8B",
        C5="#81A1C1", C6="#B48EAD", C7="#8FBCBB", C8="#ECEFF4",
        C9="#7B88A1", C10="#BF616A", C11="#A3BE8C", C12="#EBCB8B",
        C13="#81A1C1", C14="#B48EAD", C15="#8FBCBB", C16="#ECEFF4",
    ),
    "dracula": dict(
        NAME="Dracula", BG="#282A36", BG2="#44475A", FG="#F8F8F2",
        DIM="#6272A4", ACCENT="#BD93F9", BLUE="#8BE9FD", GREEN="#50FA7B",
        RED="#FF5555", CYAN="#8BE9FD", MAGENTA="#FF79C6", SEL="#44475A",
        WHITE="#FFFFFF",
        C1="#44475A", C2="#FF5555", C3="#50FA7B", C4="#F1FA8C",
        C5="#8BE9FD", C6="#FF79C6", C7="#BD93F9", C8="#F8F8F2",
        C9="#6272A4", C10="#FF5555", C11="#50FA7B", C12="#F1FA8C",
        C13="#8BE9FD", C14="#FF79C6", C15="#BD93F9", C16="#FFFFFF",
    ),
    "tokyonight": dict(
        NAME="Tokyo Night", BG="#1A1B26", BG2="#24283B", FG="#C0CAF5",
        DIM="#565F89", ACCENT="#7AA2F7", BLUE="#7AA2F7", GREEN="#9ECE6A",
        RED="#F7768E", CYAN="#7DCFFF", MAGENTA="#BB9AF7", SEL="#33467C",
        WHITE="#C0CAF5",
        C1="#24283B", C2="#F7768E", C3="#9ECE6A", C4="#E0AF68",
        C5="#7AA2F7", C6="#BB9AF7", C7="#7DCFFF", C8="#C0CAF5",
        C9="#565F89", C10="#F7768E", C11="#9ECE6A", C12="#E0AF68",
        C13="#7AA2F7", C14="#BB9AF7", C15="#7DCFFF", C16="#C0CAF5",
    ),
}

# ------------------------------------------------------------------ шаблоны

ZSHRC = """# ~/.zshrc — окружение arch + i3

HISTFILE="$HOME/.zsh_history"
HISTSIZE=10000
SAVEHIST=10000
setopt SHARE_HISTORY HIST_IGNORE_DUPS

alias ls='ls --color=auto'
alias ll='ls -la'
alias grep='grep --color=auto'

# приглашение: жёлтое >>>, синий путь, акцентное >
PROMPT='%F{yellow}>>>%f %F{blue}%~%f %F{yellow}>%f '
"""

VIMRC = """\" ~/.vimrc — окружение arch + i3
set nocompatible
syntax on
set number
set relativenumber
set termguicolors
set background=dark
set cursorline
set showcmd
set ruler
set laststatus=2
set statusline=%F\\ [%L]\\ %y\\ [%p%%]\\ %=[%c/%v]
colorscheme default
hi Normal guibg={BG} guifg={FG}
hi CursorLine guibg={BG2} guifg=NONE
hi Cursor guifg={BG} guibg={ACCENT}
hi StatusLine guibg={BG2} guifg={ACCENT}
hi Visual guibg={SEL}
hi LineNr guifg={DIM}
hi CursorLineNr guifg={ACCENT}
"""

I3CONFIG = """# ~/.config/i3/config — окружение arch + i3
set $mod Mod4
set $term gnome-terminal --working-directory=~

font pango:Monospace 10

# отступы окон
gaps inner 6
gaps outer 3
smart_gaps on

# цвета окон: рамка  фон  текст  индикатор
client.focused          {ACCENT} {BG2} {FG} {ACCENT} {ACCENT}
client.unfocused        {BG2}    {BG2} {DIM} {BG2}    {BG2}
client.focused_inactive {BG2}    {BG2} {DIM} {BG2}    {BG2}
client.placeholder      {BG2}    {BG2} {DIM} {BG2}    {BG2}

# терминал
bindsym $mod+Return exec $term

# запуск приложений
bindsym $mod+d exec --no-startup-id i3-dmenu-desktop

# рабочие столы 1–5
bindsym $mod+1 workspace number 1
bindsym $mod+2 workspace number 2
bindsym $mod+3 workspace number 3
bindsym $mod+4 workspace number 4
bindsym $mod+5 workspace number 5
bindsym $mod+Shift+1 move container to workspace number 1
bindsym $mod+Shift+2 move container to workspace number 2
bindsym $mod+Shift+3 move container to workspace number 3
bindsym $mod+Shift+4 move container to workspace number 4
bindsym $mod+Shift+5 move container to workspace number 5

# фокус
bindsym $mod+Left focus left
bindsym $mod+Down focus down
bindsym $mod+Up focus up
bindsym $mod+Right focus right

# окно
bindsym $mod+Shift+q kill
bindsym $mod+h split h
bindsym $mod+v split v
bindsym $mod+f fullscreen toggle
bindsym $mod+s layout stacking
bindsym $mod+w layout tabbed

# управление конфигом
bindsym $mod+Shift+c reload
bindsym $mod+Shift+r restart
bindsym $mod+Shift+e exec "i3-nagbar -t warning -m 'Выйти из i3?' -B 'Да' 'i3-msg exit'"

# блокировка экрана
bindsym $mod+l exec i3lock -c {BG}

# статус-бар
bar {
    position top
    status_command i3blocks
    separator_symbol " · "
    colors {
        background {BG}
        statusline {FG}
        separator  {DIM}
        focused_workspace  {ACCENT} {ACCENT} {BG}
        active_workspace   {BG2}    {BG2}    {FG}
        inactive_workspace {BG}     {BG}     {DIM}
        urgent_workspace   {RED}    {RED}    {BG}
    }
}
"""

I3BLOCKS = """# ~/.config/i3blocks/config — статус-бар arch + i3
interval=5
markup=none

[wifi]
command=nmcli -t -f active,ssid dev wifi | awk -F: '$1=="yes"{print $2; exit} $1=="да"{print $2; exit}'
interval=10
color={FG}

[theme]
command=echo {NAME}
interval=once
color={ACCENT}

[time]
command=date '+%H:%M'
interval=5
color={FG}
"""

RANGER = """# ~/.config/ranger/rc.conf — окружение arch + i3
set column_ratios 1,2
set draw_borders both
set preview_images false
set show_hidden false
"""

XINITRC = """#!/bin/sh
# ~/.xinitrc — запуск окружения arch + i3
exec i3
"""

LYCFG = """# /etc/ly/config.ini — экран входа arch + i3
clock = true
num = 6
"""

DCONF_PROFILE = """user-db:user
system-db:local
"""

DCONF_DB = """[org/gnome/terminal/legacy/profiles:]
default='pure-black'
list=['pure-black']

[org/gnome/terminal/legacy/profiles:/:pure-black]
visible-name='{NAME}'
background-color='{BG}'
foreground-color='{FG}'
cursor-background-color='{ACCENT}'
cursor-foreground-color='{BG}'
use-theme-colors=false
use-system-font=false
font='Monospace 10'
scrollbar-policy='always'
palette=['{C1}','{C2}','{C3}','{C4}','{C5}','{C6}','{C7}','{C8}','{C9}','{C10}','{C11}','{C12}','{C13}','{C14}','{C15}','{C16}']
"""

TEMPLATES = {
    "zshrc":       ("~/.zshrc", ZSHRC),
    "vimrc":       ("~/.vimrc", VIMRC),
    "i3config":    ("~/.config/i3/config", I3CONFIG),
    "i3blocks":    ("~/.config/i3blocks/config", I3BLOCKS),
    "ranger":      ("~/.config/ranger/rc.conf", RANGER),
    "xinitrc":     ("~/.xinitrc", XINITRC),
    "lycfg":       ("/etc/ly/config.ini", LYCFG),
    "dconf-prof":  ("/etc/dconf/profile/user", DCONF_PROFILE),
    "dconf-db":    ("/etc/dconf/db/local.d/00-gnome-terminal", DCONF_DB),
}

PACKAGES = [
    "base-devel", "git", "zsh", "zsh-completions", "vim", "ranger",
    "gnome-terminal", "dconf", "i3-wm", "i3blocks", "i3lock",
    "xorg-server", "xorg-xinit", "xorg-xrandr", "xf86-video-intel",
    "mesa", "intel-media-driver", "vulkan-intel",
    "sof-firmware", "linux-firmware", "networkmanager",
    "ly", "ttf-dejavu",
]

# ------------------------------------------------------------------- цвета

class C:
    RESET = "\x1b[0m"
    BOLD = "\x1b[1m"
    DIMC = "\x1b[2m"
    BLUE = "\x1b[34m"
    YELLOW = "\x1b[33m"
    GREY = "\x1b[90m"
    GREEN = "\x1b[32m"
    RED = "\x1b[31m"
    WHITE = "\x1b[97m"

ANSI_THEME = {
    "pureblack":   dict(BLUE=C.BLUE, YELLOW=C.YELLOW, FG=C.WHITE),
    "gruvbox":     dict(BLUE="\x1b[38;5;109m", YELLOW="\x1b[38;5;214m", FG="\x1b[38;5;223m"),
    "nord":        dict(BLUE="\x1b[38;5;110m", YELLOW="\x1b[38;5;222m", FG="\x1b[38;5;189m"),
    "dracula":     dict(BLUE="\x1b[38;5;117m", YELLOW="\x1b[38;5;141m", FG="\x1b[38;5;231m"),
    "tokyonight":  dict(BLUE="\x1b[38;5;75m",  YELLOW="\x1b[38;5;143m", FG="\x1b[38;5;152m"),
}

LOGO_TOP = [
    "        █████████████        ",
    "      ██████████████████      ",
    "     ████████████████████     ",
    "     ████████████████████     ",
    "     ████████████████████     ",
]
LOGO_BOT = [
    "     ████████████████████     ",
    "     ████████████████████     ",
    "     ████████████████████     ",
    "      ██████████████████      ",
    "        █████████████        ",
]

def apply_tokens(text, theme):
    for key, val in theme.items():
        text = text.replace("{" + key + "}", val)
    return text

def print_banner(theme):
    ansi = ANSI_THEME[theme["NAME"].lower()] if theme["NAME"].lower() in ANSI_THEME else ANSI_THEME["pureblack"]
    blue, yellow, fg = ansi["BLUE"], ansi["YELLOW"], ansi["FG"]
    print()
    lines = [
        "  arch + i3 · python",
        "  установщик окружения i3wm",
        "  версия " + VERSION,
    ]
    for i in range(5):
        print("  " + blue + LOGO_TOP[i] + C.RESET + "   " + B(fg, lines[i] if i < len(lines) else ""))
    for i in range(5):
        print("  " + yellow + LOGO_BOT[i] + C.RESET + "   " + B(fg, lines[5 + i] if 5 + i < len(lines) else ""))
    print()
    pal = "  ".join("\x1b[38;5;208m█" if False else "█" for _ in ())
    blocks = " ".join(esc_bg(c) + "  " + C.RESET for c in
                      (theme["BG"], theme["BG2"], theme["FG"], theme["ACCENT"], theme["BLUE"]))
    labels = " ".join(theme[k].ljust(7) for k in ("BG", "BG2", "FG", "ACCENT", "BLUE"))
    print("   " + blocks)
    print("   " + C.GREY + labels + C.RESET)
    print("   палитра: " + theme["NAME"] + " · v" + VERSION)
    print()

def esc_bg(hexcol):
    r, g, b = int(hexcol[1:3], 16), int(hexcol[3:5], 16), int(hexcol[5:7], 16)
    return "\x1b[48;2;%d;%d;%dm" % (r, g, b)

def B(color, text):
    return color + text + C.RESET

def esc_fg(hexcol, text):
    r, g, b = int(hexcol[1:3], 16), int(hexcol[3:5], 16), int(hexcol[5:7], 16)
    return "\x1b[38;2;%d;%d;%dm%s\x1b[0m" % (r, g, b, text)

# ------------------------------------------------------------------ утилиты

def home_info():
    user = os.environ.get("SUDO_USER", "")
    if user and user != "root":
        return Path("/home") / user, user
    import pwd
    pw = pwd.getpwuid(os.getuid())
    return Path(pw.pw_dir), pw.pw_name

def write_home(rel, content, mode=None):
    path = home_info()[0] / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    if mode:
        os.chmod(path, mode)
    user = home_info()[1]
    subprocess.run(["chown", "-R", user + ":" + user, str(path.parent)], check=False)
    print("  создан  " + str(path))

def write_sys(path, content):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    print("  создан  " + str(p))

def run(cmd):
    print("  $" + " ".join(cmd))
    subprocess.run(cmd, check=True)

def ok(msg):
    print(C.GREEN + "  ✓" + C.RESET + " " + msg)

def warn(msg):
    print(C.YELLOW + "  !" + C.RESET + " " + msg)

# -------------------------------------------------------------------- шаги

def step_packages(theme):
    print("Шаг 1 · Системные пакеты")
    run(["pacman", "-S", "--needed", "--noconfirm"] + PACKAGES)
    ok("пакеты установлены")

def step_locale(theme):
    print("Шаг 2 · Локаль, время и часовой пояс")
    gen = Path("/etc/locale.gen")
    text = gen.read_text(encoding="utf-8")
    for loc in ("ru_RU.UTF-8", "en_US.UTF-8"):
        text = text.replace("#" + loc, loc)
    gen.write_text(text, encoding="utf-8")
    run(["locale-gen"])
    Path("/etc/locale.conf").write_text("LANG=ru_RU.UTF-8\n", encoding="utf-8")
    try:
        tz = input("  часовой пояс [Europe/Moscow]: ").strip() or "Europe/Moscow"
    except EOFError:
        tz = "Europe/Moscow"
    zone = Path("/usr/share/zoneinfo") / tz
    if zone.exists():
        if Path("/etc/localtime").exists() or Path("/etc/localtime").is_symlink():
            Path("/etc/localtime").unlink()
        zone.symlink_to("/etc/localtime")
        subprocess.run(["hwclock", "--systohc"], check=False)
        ok("часовой пояс " + tz)
    else:
        warn("зона " + tz + " не найдена, пропущено")

def step_zsh(theme):
    print("Шаг 3 · zsh и приглашение")
    user, _ = home_info()
    run(["chsh", "-s", "/usr/bin/zsh", user.name])
    write_home(".zshrc", apply_tokens(ZSHRC, theme))
    ok("промпт: >>> путь >")

def step_terminal(theme):
    print("Шаг 4 · gnome-terminal — тема " + theme["NAME"])
    write_sys("/etc/dconf/profile/user", apply_tokens(DCONF_PROFILE, theme))
    write_sys("/etc/dconf/db/local.d/00-gnome-terminal", apply_tokens(DCONF_DB, theme))
    run(["dconf", "update"])
    ok("профиль pure-black установлен системно")

def step_vim(theme):
    print("Шаг 5 · vim")
    write_home(".vimrc", apply_tokens(VIMRC, theme))
    ok("vim настроен")

def step_i3(theme):
    print("Шаг 6 · i3wm — конфиг и горячие клавиши")
    write_home(".config/i3/config", apply_tokens(I3CONFIG, theme))
    ok("i3 настроен")

def step_i3blocks(theme):
    print("Шаг 7 · i3blocks — статус-бар")
    write_home(".config/i3blocks/config", apply_tokens(I3BLOCKS, theme))
    ok("i3blocks настроен")

def step_ranger(theme):
    print("Шаг 8 · ranger — файловый менеджер")
    write_home(".config/ranger/rc.conf", apply_tokens(RANGER, theme))
    ok("ranger настроен")

def step_xinit(theme):
    print("Шаг 9 · xinitrc — запуск i3")
    write_home(".xinitrc", apply_tokens(XINITRC, theme), mode=0o755)
    ok("xinitrc готов")

def step_ly(theme):
    print("Шаг 10 · ly — экран входа")
    write_sys("/etc/ly/config.ini", apply_tokens(LYCFG, theme))
    subprocess.run(["systemctl", "enable", "ly"], check=False)
    ok("ly включён как менеджер входа")

def step_drivers(theme):
    print("Шаг 11 · Драйверы Intel и звук")
    run(["pacman", "-S", "--needed", "--noconfirm",
         "mesa", "intel-media-driver", "vulkan-intel", "sof-firmware", "linux-firmware"])
    subprocess.run(["systemctl", "enable", "NetworkManager"], check=False)
    ok("графика Intel и звук SOF готовы")

STEPS = [
    (1, "Системные пакеты", step_packages),
    (2, "Локаль, время и часовой пояс", step_locale),
    (3, "zsh и приглашение", step_zsh),
    (4, "gnome-terminal — тема", step_terminal),
    (5, "vim", step_vim),
    (6, "i3wm — конфиг и горячие клавиши", step_i3),
    (7, "i3blocks — статус-бар", step_i3blocks),
    (8, "ranger — файловый менеджер", step_ranger),
    (9, "xinitrc — запуск i3", step_xinit),
    (10, "ly — экран входа", step_ly),
    (11, "Драйверы Intel и звук", step_drivers),
]

def run_all(theme):
    for num, title, fn in STEPS:
        try:
            fn(theme)
        except subprocess.CalledProcessError as e:
            warn("шаг " + str(num) + " завершился с кодом " + str(e.returncode))
        print()
    print(B(C.GREEN, "Готово! Перезагрузите систему: sudo reboot"))
    print("После входа запустится i3; терминал — " + B(C.YELLOW, "$mod+Return") + ".")

# ----------------------------------------------------------------- проверка

def verify(theme):
    home, _ = home_info()
    checks = [
        ("gnome-terminal в системе", shutil.which("gnome-terminal") is not None),
        ("i3 в системе", shutil.which("i3") is not None),
        ("i3blocks в системе", shutil.which("i3blocks") is not None),
        ("ly в системе", shutil.which("ly") is not None),
        ("~/.zshrc", (home / ".zshrc").exists()),
        ("~/.vimrc", (home / ".vimrc").exists()),
        ("~/.config/i3/config", (home / ".config/i3/config").exists()),
        ("~/.config/i3blocks/config", (home / ".config/i3blocks/config").exists()),
        ("~/.config/ranger/rc.conf", (home / ".config/ranger/rc.conf").exists()),
        ("~/.xinitrc", (home / ".xinitrc").exists()),
        ("/etc/dconf/profile/user", Path("/etc/dconf/profile/user").exists()),
        ("/etc/dconf/db/local.d/00-gnome-terminal",
         Path("/etc/dconf/db/local.d/00-gnome-terminal").exists()),
        ("/etc/dconf/db/local (собранная база)", Path("/etc/dconf/db/local").exists()),
        ("/etc/ly/config.ini", Path("/etc/ly/config.ini").exists()),
    ]
    print("Проверка окружения · тема " + theme["NAME"] + " · v" + VERSION)
    print()
    fails = 0
    for name, state in checks:
        if state:
            ok(name)
        else:
            warn(name)
            fails += 1
    print()
    if fails == 0:
        print(B(C.GREEN, "Все проверки пройдены — окружение готово."))
    else:
        print(B(C.YELLOW, "Не пройдено проверок: " + str(fails)))
    return fails == 0

# ------------------------------------------------------------------- баннер

def print_menu(theme):
    print("Шаги установки:")
    for num, title, _ in STEPS:
        print("   " + B(C.YELLOW, str(num).rjust(2)) + "  " + title)
    print()
    print("Клавиши: " + B(C.YELLOW, "a") + " — всё · "
          + B(C.YELLOW, "v") + " — проверка · "
          + B(C.YELLOW, "t") + " — тема · "
          + B(C.YELLOW, "1-11") + " — шаг · "
          + B(C.YELLOW, "q") + " — выход")
    print()

def choose_theme(current):
    print("Темы оформления:")
    for i, name in enumerate(THEME_ORDER, 1):
        mark = "→ " if name == current else "  "
        pal = THEMES[name]
        sw = " ".join(esc_bg(pal[k]) + "  " + C.RESET for k in ("BG", "BG2", "FG", "ACCENT", "BLUE"))
        print("   " + mark + str(i) + ". " + pal["NAME"].ljust(12) + sw)
    try:
        pick = input("Номер темы (Enter — оставить): ").strip()
    except EOFError:
        return current
    if pick.isdigit() and 1 <= int(pick) <= len(THEME_ORDER):
        name = THEME_ORDER[int(pick) - 1]
        print("тема: " + B(C.YELLOW, THEMES[name]["NAME"]))
        return THEMES[name]
    return current

def check_internal():
    total = 0
    for name in THEME_ORDER:
        theme = THEMES[name]
        for tname, (_, raw) in TEMPLATES.items():
            rendered = apply_tokens(raw, theme)
            for key in theme:
                if ("{" + key + "}") in rendered:
                    print("ОШИБКА: токен " + key + " не заменён в " + tname + "/" + name)
                    return False
            total += 1
    print("Внутренняя проверка: " + str(len(TEMPLATES)) + " шаблонов × "
          + str(len(THEMES)) + " тем — OK (" + str(total) + " рендеров)")
    print("версия " + VERSION + " · имя " + SCRIPT_NAME)
    return True

# -------------------------------------------------------------------- меню

def interactive(theme, theme_name):
    print_banner(theme)
    print_menu(theme)
    while True:
        try:
            key = input(B(C.WHITE, "arch+i3 > ")).strip().lower()
        except EOFError:
            break
        if key == "q":
            print("Выход. До встречи!")
            break
        elif key == "a":
            run_all(theme)
        elif key == "v":
            verify(theme)
        elif key == "t":
            theme = choose_theme(theme["NAME"].lower())
            print_banner(theme)
        elif key.isdigit() and 1 <= int(key) <= len(STEPS):
            num, title, fn = STEPS[int(key) - 1]
            try:
                fn(theme)
            except subprocess.CalledProcessError as e:
                warn("код возврата " + str(e.returncode))
        elif key == "":
            continue
        else:
            warn("неизвестная клавиша: " + key)

def main():
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME,
                                     description="установщик окружения arch + i3")
    parser.add_argument("--theme", default="pureblack",
                        help="тема: " + ", ".join(THEME_ORDER))
    parser.add_argument("--check", action="store_true",
                        help="внутренняя проверка шаблонов и тем")
    args = parser.parse_args()

    if args.check:
        sys.exit(0 if check_internal() else 1)

    if args.theme not in THEMES:
        print("Неизвестная тема: " + args.theme)
        print("Доступны: " + ", ".join(THEME_ORDER))
        sys.exit(1)
    theme = THEMES[args.theme]

    if os.geteuid() != 0:
        print("Запускайте с sudo: sudo python3 " + SCRIPT_NAME + " --theme " + args.theme)
        sys.exit(1)

    interactive(theme, args.theme)

if __name__ == "__main__":
    main()
