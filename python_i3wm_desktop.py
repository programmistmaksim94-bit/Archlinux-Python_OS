#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
python_i3wm_desktop.py — интерактивный установщик Arch Linux + i3wm.
Версия: 2.9

Запуск:   sudo python3 python_i3wm_desktop.py [--theme pureblack]
Проверка: python3 python_i3wm_desktop.py --check

Изменения в 2.9:
  - звук: добавлен sof-firmware (звук на ноутбуках Intel 2019+ через SOF)
  - видео: для Intel добавлен intel-media-driver (аппаратное ускорение, VA-API)

Изменения в 2.8:
  - Alacritty: конфиг переведён в alacritty.toml (yaml не читается с 0.13)
  - убран несуществующий пакет vulkan-driver; драйвер подбирается по GPU
  - PipeWire: wireplumber в пакетах, юниты включаются через --global
  - добавлены networkmanager, network-manager-applet, polkit-gnome,
    xorg-setxkbmap
  - i3: добавлены базовые биндинги (kill/focus/move/workspaces)
  - GTK-тема GParted: корректный CSS (одинарные фигурные скобки)
  - zshrc: корректный промпт без двойных скобок
  - файлы в домашнем каталоге создаются с владельцем user (и каталоги тоже)
"""

import argparse
import getpass
import os
import pwd as pwdmod
import re
import shutil
import subprocess
import sys

VERSION = "2.9"
SCRIPT_NAME = "python_i3wm_desktop.py"

# ------------------------------------------------------------ ПАЛИТРЫ ТЕМ ---

THEMES = {
    "pureblack": {
        "name": "Pure Black",
        "bg": "#000000", "bg_light": "#0d0d0d", "bg_hover": "#1a1a1a",
        "bg_deep": "#050505",
        "fg": "#e8e8e8", "dim": "#8a8f9a",
        "accent": "#FFD43B", "accent_hi": "#ffe066",
        "sel": "#3a3f4b", "border_unfocused": "#262626",
        "arch": "#1793D1", "cursor": "#FFD43B", "danger": "#f7768e",
    },
    "dracula": {
        "name": "Dracula",
        "bg": "#282a36", "bg_light": "#21222c", "bg_hover": "#343746",
        "bg_deep": "#1e2029",
        "fg": "#f8f8f2", "dim": "#6272a4",
        "accent": "#bd93f9", "accent_hi": "#d6b3ff",
        "sel": "#44475a", "border_unfocused": "#44475a",
        "arch": "#8be9fd", "cursor": "#f8f8f2", "danger": "#ff5555",
    },
    "nord": {
        "name": "Nord",
        "bg": "#2e3440", "bg_light": "#3b4252", "bg_hover": "#434c5e",
        "bg_deep": "#292e39",
        "fg": "#eceff4", "dim": "#7b88a1",
        "accent": "#88c0d0", "accent_hi": "#8fbcbb",
        "sel": "#4c566a", "border_unfocused": "#3b4252",
        "arch": "#81a1c1", "cursor": "#d8dee9", "danger": "#bf616a",
    },
    "monokai": {
        "name": "Monokai",
        "bg": "#272822", "bg_light": "#1f201a", "bg_hover": "#3e3d32",
        "bg_deep": "#1d1e19",
        "fg": "#f8f8f2", "dim": "#75715e",
        "accent": "#a6e22e", "accent_hi": "#e6db74",
        "sel": "#49483e", "border_unfocused": "#3e3d32",
        "arch": "#66d9ef", "cursor": "#f92672", "danger": "#f92672",
    },
    "gruvbox": {
        "name": "Gruvbox",
        "bg": "#282828", "bg_light": "#3c3836", "bg_hover": "#504945",
        "bg_deep": "#1d2021",
        "fg": "#ebdbb2", "dim": "#928374",
        "accent": "#fabd2f", "accent_hi": "#d3869b",
        "sel": "#504945", "border_unfocused": "#3c3836",
        "arch": "#83a598", "cursor": "#ebdbb2", "danger": "#fb4934",
    },
}

PACKAGES = [
    "i3", "i3blocks", "i3lock", "rofi", "zsh", "alacritty", "vim",
    "ranger", "ly", "gparted", "xorg-server", "xorg-xinit",
    "xorg-setxkbmap",
    "alsa-utils", "pipewire", "pipewire-pulse", "wireplumber",
    "sof-firmware",
    "networkmanager", "network-manager-applet", "polkit-gnome",
    "ttf-dejavu", "maim", "scrot",
]

# ---------------------------------------------------------------- ШАБЛОНЫ ---

T_I3 = """\
# ~/.config/i3/config — {THEME_NAME} · setup_desktop.py v{VERSION}
set $mod Mod4
font pango:monospace 10

# автозапуск
exec --no-startup-id setxkbmap "us,ru" -option "grp:alt_shift_toggle"
exec --no-startup-id nm-applet
exec_always --no-startup-id /usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1

# цвета из темы
client.focused          {SEL} {SEL} {FG} {ACCENT} {ACCENT}
client.focused_inactive {BORDER_UNFOCUSED} {BORDER_UNFOCUSED} {DIM} {BORDER_UNFOCUSED} {BORDER_UNFOCUSED}
client.unfocused        {BORDER_UNFOCUSED} {BORDER_UNFOCUSED} {DIM} {BORDER_UNFOCUSED} {BORDER_UNFOCUSED}

bar {
    position top
    status_command i3blocks
    colors {
        background {BG_LIGHT}
        statusline {FG}
        separator  {DIM}
        focused_workspace  {ACCENT} {ACCENT} {BG}
        inactive_workspace {BG_LIGHT} {BG_LIGHT} {DIM}
    }
}

# окна: фокус и перемещение
bindsym $mod+Left focus left
bindsym $mod+Down focus down
bindsym $mod+Up focus up
bindsym $mod+Right focus right
bindsym $mod+Shift+Left move left
bindsym $mod+Shift+Down move down
bindsym $mod+Shift+Up move up
bindsym $mod+Shift+Right move right
bindsym $mod+Shift+q kill
bindsym $mod+f fullscreen toggle
bindsym $mod+v split v
bindsym $mod+h split h
bindsym $mod+Shift+space floating toggle

# рабочие столы
bindsym $mod+1 workspace number 1
bindsym $mod+2 workspace number 2
bindsym $mod+3 workspace number 3
bindsym $mod+4 workspace number 4
bindsym $mod+5 workspace number 5

# запуск и выход
bindsym $mod+Return exec i3-sensible-terminal
bindsym $mod+d exec rofi -show drun
bindsym $mod+Shift+r restart
bindsym $mod+Shift+e exec "i3-nagbar -t warning -m 'Выйти из i3?' -B 'Да' 'i3-msg exit'"

# GParted в теме установщика
bindsym $mod+g exec --no-startup-id sh -c 'GTK_THEME=GParted-{THEME_KEY} pkexec gparted'

# интервалы под небольшой экран
gaps inner 6
gaps outer 3
"""

T_ZSHRC = """\
# ~/.zshrc — {THEME_NAME} · setup_desktop.py v{VERSION}
autoload -Uz promptinit && promptinit
PROMPT='%F{yellow}>>>%f %F{cyan}%~%f %# '
setopt autocd correct histignorealldups
HISTFILE=~/.zsh_history
HISTSIZE=10000
SAVEHIST=10000
alias ls='ls --color=auto'
alias ll='ls -la'
alias gparted='GTK_THEME=GParted-{THEME_KEY} pkexec gparted'
"""

T_ALACRITTY = """\
# ~/.config/alacritty/alacritty.toml — {THEME_NAME} · setup_desktop.py v{VERSION}
# alacritty >= 0.13 читает только TOML

[colors.primary]
background = "{AL_BG_HEX}"
foreground = "{AL_FG_HEX}"

[colors.cursor]
cursor = "{AL_ACCENT_HEX}"
text = "{AL_BG_HEX}"

[colors.normal]
black = "{AL_BG_LIGHT_HEX}"
red = "{AL_DANGER_HEX}"
green = "{AL_ACCENT_HEX}"
yellow = "{AL_ACCENT_HI_HEX}"
white = "{AL_FG_HEX}"

[font]
size = 9.5

[shell]
program = "/usr/bin/zsh"
"""

T_VIMRC = """\
" ~/.vimrc — {THEME_NAME} · setup_desktop.py v{VERSION}
syntax on
set number relativenumber
set expandtab tabstop=4 shiftwidth=4
set termguicolors
colorscheme default
let g:python_recommended_style = 1
"""

T_I3BLOCKS = """\
# ~/.config/i3blocks/config — {THEME_NAME} · setup_desktop.py v{VERSION}
[network]
command=ip -4 addr show scope global 2>/dev/null | grep -oP '(?<=inet\\s)\\d+(\\.\\d+){3}' | head -n 1
interval=10
separator=false

[time]
command=date '+%H:%M'
interval=60

[title]
command=echo "{THEME_NAME}"
interval=once
"""

T_RANGER = """\
# ~/.config/ranger/rc.conf — {THEME_NAME} · setup_desktop.py v{VERSION}
set viewmode miller
set column_ratios 1,2
set draw_borders true
set show_hidden false
"""

T_XINITRC = """\
# ~/.xinitrc — setup_desktop.py v{VERSION}
exec i3
"""

T_GPARTED_CSS = """\
/* GTK-тема GParted-{THEME_KEY} — сгенерировано setup_desktop.py v{VERSION} */
window { background-color: {BG}; color: {FG}; }
menubar, toolbar, headerbar { background-color: {BG_LIGHT}; color: {FG}; }
treeview { background-color: {BG_DEEP}; color: {FG}; }
treeview:selected { background-color: {SEL}; color: {FG}; }
scrollbar { background-color: {BG}; }
scrollbar trough { background-color: {BG_DEEP}; }
scrollbar slider { background-color: {BORDER_UNFOCUSED}; }
button { background-color: {BG_LIGHT}; color: {FG}; }
button:hover { background-color: {BG_HOVER}; }
button:active { background-color: {SEL}; }
label.warning { color: {DANGER}; }
progressbar trough { background-color: {BG_DEEP}; }
progressbar progress { background-color: {ACCENT}; }
entry { background-color: {BG_DEEP}; color: {FG}; }
entry:focus { border-color: {ACCENT}; }
"""

TEMPLATES = {
    "i3": T_I3,
    "zsh": T_ZSHRC,
    "alacritty": T_ALACRITTY,
    "vim": T_VIMRC,
    "i3blocks": T_I3BLOCKS,
    "ranger": T_RANGER,
    "xinitrc": T_XINITRC,
    "gparted-css": T_GPARTED_CSS,
}


def build_tokens(theme_key, user, home, py_version):
    p = THEMES[theme_key]
    return {
        "BG": p["bg"], "BG_LIGHT": p["bg_light"], "BG_HOVER": p["bg_hover"],
        "BG_DEEP": p["bg_deep"], "FG": p["fg"], "DIM": p["dim"],
        "ACCENT": p["accent"], "ACCENT_HI": p["accent_hi"],
        "SEL": p["sel"], "BORDER_UNFOCUSED": p["border_unfocused"],
        "ARCH": p["arch"], "CURSOR": p["cursor"], "DANGER": p["danger"],
        "AL_BG_HEX": p["bg"], "AL_FG_HEX": p["fg"],
        "AL_BG_LIGHT_HEX": p["bg_light"], "AL_ACCENT_HEX": p["accent"],
        "AL_ACCENT_HI_HEX": p["accent_hi"], "AL_DANGER_HEX": p["danger"],
        "THEME_KEY": theme_key, "THEME_NAME": p["name"],
        "USER": user, "HOME": home, "PY_VERSION": py_version,
        "VERSION": VERSION, "SCRIPT_NAME": SCRIPT_NAME,
    }


TOKEN_RE = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")


def render(tpl, tokens):
    return TOKEN_RE.sub(lambda m: tokens.get(m.group(1), m.group(0)), tpl)

# --------------------------------------------------------- ЛОГОТИП И БАННЕР ---

PY_LOGO = (
    "   BBBBBBBBBBBBBBBBBBBBBBBB",
    "  BBBBBBBBBBBBBBBBBBBBBBBBBB",
    "  BB  B  BBBBBBBBBBBBBBBBBBBB",
    "  B   B  BBBBBBBBBBBBBBBBBBBB",
    "   BBBBBBBBBBBBBBBBBBBBBBBBBB",
    "                     BBBBBBBB",
    "                     BBBBBBBB",
    "     YYYYYYYY        BBBBBBBB",
    "    YYYYYYYYYY    BBBBBBBBBBB",
    "    YYYYYYYYYYY BBBBBBBBBBBBB",
    "    YYYYYYYYYY BBBBBBBBBBBBBB",
    "    YYYYYYYY   BBBBBBBBBBBBBB",
    "    YYYYYYY     BBBBBBBBBBBB",
    "    YYYYYYY",
    "    YYYYYYY",
    "    YYYYYYYYYYYYYYYYYYYYYYYYY",
    "    YYYYYYYYYYYYYYYYYYY  Y   Y",
    "    YYYYYYYYYYYYYYYYYYY  Y  YY",
    "    YYYYYYYYYYYYYYYYYYYYYYYYYY",
    "      YYYYYYYYYYYYYYYYYYYYYYY",
)

_ANSI = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None \
        and os.environ.get("TERM", "") != "dumb"


def _tc(hexcolor, text, bold=False):
    if not _ANSI:
        return text
    r, g, b = (int(hexcolor[i:i + 2], 16) for i in (1, 3, 5))
    return "\033[38;2;{0};{1};{2}{3}m{4}\033[0m".format(
        r, g, b, ";1" if bold else "", text)


STEPS_A = [("1", "пакеты"), ("2", "локаль"), ("3", "zsh"),
           ("4", "терминал"), ("5", "vim"), ("6", "i3")]
STEPS_B = [("7", "i3blocks"), ("8", "ranger"), ("9", "xinitrc"),
           ("10", "ly"), ("11", "драйверы"), ("", "")]


def print_banner(theme, version, py_version):
    p = THEMES[theme]
    accent, fg, dim, arch = p["accent"], p["fg"], p["dim"], p["arch"]
    swatches = [p[k] for k in ("sel", "border_unfocused", "dim",
                               "arch", "accent", "cursor")]

    def item(k, n):
        return _tc(accent, "[{0}]".format(k), bold=True) + _tc(fg, " {0}".format(n))

    def col(items, width=13):
        out = []
        for k, n in items:
            if k:
                plain = "[{0}] {1}".format(k, n)
                out.append(item(k, n) + " " * (width - len(plain)))
            else:
                out.append(" " * width)
        return out

    rows = []
    for i in range(len(PY_LOGO)):
        row = ""
        for ch in PY_LOGO[i]:
            c = {"B": arch, "Y": accent}.get(ch)
            if c:
                row += _tc(c, "█")
            elif not _ANSI and ch == "Y":
                row += "▓"
            else:
                row += " "
        rows.append(row)

    right = [
        _tc(accent, SCRIPT_NAME, bold=True) + _tc(fg, " v{0}".format(version)),
        _tc(accent, p["name"].upper(), bold=True),
        _tc(dim, "arch + i3 · python {0}".format(py_version)),
        " ".join(_tc(c, "██") for c in swatches),
        "",
    ]
    right += [a + b for a, b in zip(col(STEPS_A), col(STEPS_B))]
    right += [
        "",
        item("a", "всё") + "   " + item("v", "проверка"),
        item("t", "тема") + "  " + item("q", "выход"),
    ]
    while len(right) < len(PY_LOGO):
        right.append("")

    for i in range(len(PY_LOGO)):
        print(rows[i] + "   " + right[i])

# ---------------------------------------------------------------- УСТАНОВЩИК ---

STEPS = {
    "1":  ("пакеты + GParted", "install_packages"),
    "2":  ("локаль",           "set_locale"),
    "3":  ("zsh",              "setup_zsh"),
    "4":  ("терминал",         "setup_terminal"),
    "5":  ("vim",              "setup_vim"),
    "6":  ("i3",               "setup_i3"),
    "7":  ("i3blocks",         "setup_i3blocks"),
    "8":  ("ranger",           "setup_ranger"),
    "9":  ("xinitrc",          "setup_xinitrc"),
    "10": ("ly",               "install_ly"),
    "11": ("драйверы и звук",  "setup_drivers"),
}
STEPS_ORDER = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11"]


class Installer:
    def __init__(self, user, home, theme):
        self.user, self.home, self.theme = user, home, theme
        self.py_version = "{0}.{1}.{2}".format(*sys.version_info[:3])
        self.tokens = build_tokens(theme, user, home, self.py_version)

    # --- хелперы ---
    def _home_path(self, rel):
        return os.path.join(self.home, rel)

    def _pwnam(self):
        try:
            return pwdmod.getpwnam(self.user)
        except KeyError:
            return None

    def _chown_tree(self, path):
        """Отдаёт пользователю сам путь и все каталоги до его home."""
        pwn = self._pwnam()
        if not pwn:
            return
        cur = os.path.abspath(path)
        root = os.path.abspath(self.home)
        while cur.startswith(root + os.sep):
            try:
                os.chown(cur, pwn.pw_uid, pwn.pw_gid)
            except OSError:
                pass
            if cur == root:
                break
            cur = os.path.dirname(cur)

    def _write_home(self, rel, content, mode=None):
        path = self._home_path(rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        if mode:
            os.chmod(path, mode)
        self._chown_tree(path)
        return path

    def _write_root(self, path, content, mode=None):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        if mode:
            os.chmod(path, mode)

    def _run(self, cmd):
        print("  $ " + " ".join(cmd))
        return subprocess.run(cmd).returncode == 0

    # --- шаги ---
    def install_packages(self):
        ok = self._run(["pacman", "-S", "--noconfirm", "--needed"] + PACKAGES)
        if not ok:
            return False
        name = "GParted-{0}".format(self.theme)
        self._write_root(
            os.path.join("/usr/share/themes", name, "gtk-3.0", "gtk.css"),
            render(T_GPARTED_CSS, self.tokens))
        print("  [готово] GTK-тема {0} установлена".format(name))
        return True

    def set_locale(self):
        conf = "/etc/locale.gen"
        try:
            text = open(conf, encoding="utf-8").read()
        except OSError:
            text = ""
        text = text.replace("#ru_RU.UTF-8 UTF-8", "ru_RU.UTF-8 UTF-8")
        if "ru_RU.UTF-8 UTF-8" not in text:
            text += "\nru_RU.UTF-8 UTF-8\n"
        self._write_root(conf, text)
        ok = self._run(["locale-gen"])
        self._write_root("/etc/locale.conf", "LANG=ru_RU.UTF-8\n")
        return ok

    def setup_zsh(self):
        self._write_home(".zshrc", render(T_ZSHRC, self.tokens))
        return self._run(["chsh", "-s", "/usr/bin/zsh", self.user])

    def setup_terminal(self):
        self._write_home(".config/alacritty/alacritty.toml",
                         render(T_ALACRITTY, self.tokens))
        # убираем мёртвый yaml от старых версий скрипта
        old = self._home_path(".config/alacritty/alacritty.yml")
        if os.path.isfile(old):
            try:
                os.remove(old)
            except OSError:
                pass
        return True

    def setup_vim(self):
        self._write_home(".vimrc", render(T_VIMRC, self.tokens))
        return True

    def setup_i3(self):
        self._write_home(".config/i3/config", render(T_I3, self.tokens))
        return True

    def setup_i3blocks(self):
        self._write_home(".config/i3blocks/config",
                         render(T_I3BLOCKS, self.tokens))
        return True

    def setup_ranger(self):
        self._write_home(".config/ranger/rc.conf",
                         render(T_RANGER, self.tokens))
        return True

    def setup_xinitrc(self):
        self._write_home(".xinitrc", render(T_XINITRC, self.tokens))
        return True

    def install_ly(self):
        return self._run(["systemctl", "enable", "ly.service"])

    def _gpu_vendor(self):
        """Определяет вендора GPU по /sys/class/drm (0x8086 intel,
        0x1002 amd, 0x10de nvidia)."""
        base = "/sys/class/drm"
        try:
            cards = os.listdir(base)
        except OSError:
            return None
        for card in cards:
            if not card.startswith("card"):
                continue
            try:
                with open(os.path.join(base, card, "device", "vendor")) as f:
                    v = f.read().strip().lower()
            except OSError:
                continue
            if v == "0x8086":
                return "intel"
            if v == "0x1002":
                return "amd"
            if v == "0x10de":
                return "nvidia"
        return None

    def setup_drivers(self):
        vendor = self._gpu_vendor()
        pkgs = ["mesa"]
        if vendor == "intel":
            pkgs.append("vulkan-intel")
            pkgs.append("intel-media-driver")
        elif vendor == "amd":
            pkgs.append("vulkan-radeon")
        elif vendor == "nvidia":
            pkgs.append("nvidia-utils")
        print("  GPU: {0} → {1}".format(vendor or "не определён",
                                        ", ".join(pkgs)))
        ok = self._run(["pacman", "-S", "--noconfirm", "--needed"] + pkgs)
        # юниты юзера включаем глобально: работает из-под root до логина
        self._run(["systemctl", "--global", "enable",
                   "pipewire.service", "pipewire-pulse.service",
                   "wireplumber.service"])
        return ok

    # --- запуск ---
    def run_step(self, key):
        if key not in STEPS:
            print("[подсказка] нет шага [{0}]".format(key))
            return
        name, meth = STEPS[key]
        print()
        try:
            ok = bool(getattr(self, meth)())
        except Exception as exc:
            print("  [ошибка] {0}".format(exc))
            ok = False
        print("  [{0}] {1}".format("готово" if ok else "ошибка", name))

    def run_all(self):
        print("Запуск всех шагов…")
        for key in STEPS_ORDER:
            self.run_step(key)
        print()
        self.verify()

    def verify(self):
        checks = [
            ("gparted в системе", shutil.which("gparted") is not None),
            ("тема GParted", os.path.isdir(
                "/usr/share/themes/GParted-" + self.theme)),
            ("i3 конфиг", os.path.isfile(self._home_path(".config/i3/config"))),
            ("zsh конфиг", os.path.isfile(self._home_path(".zshrc"))),
            ("alacritty (toml)", os.path.isfile(self._home_path(
                ".config/alacritty/alacritty.toml"))),
            ("vimrc", os.path.isfile(self._home_path(".vimrc"))),
            ("i3blocks", os.path.isfile(self._home_path(
                ".config/i3blocks/config"))),
            ("ranger", os.path.isfile(self._home_path(
                ".config/ranger/rc.conf"))),
            ("xinitrc", os.path.isfile(self._home_path(".xinitrc"))),
            ("wireplumber", shutil.which("wireplumber") is not None),
            ("networkmanager", shutil.which("NetworkManager") is not None),
        ]
        for name, ok in checks:
            print("  [{0}] {1}".format("готово" if ok else "нет", name))
        missing = [n for n, ok in checks if not ok]
        if missing:
            print("[подсказка] не найдено: {0}".format(", ".join(missing)))
        return not missing

    def menu(self):
        print_banner(self.theme, VERSION, self.py_version)
        while True:
            acc = THEMES[self.theme]["accent"]
            print(_tc(acc, ">>> ") + "Выбор:", end=" ")
            try:
                choice = input().strip().lower()
            except EOFError:
                return
            if choice == "q":
                return
            if choice == "t":
                order = list(THEMES)
                self.theme = order[(order.index(self.theme) + 1) % len(order)]
                self.tokens = build_tokens(self.theme, self.user, self.home,
                                           self.py_version)
                print_banner(self.theme, VERSION, self.py_version)
                continue
            if choice == "a":
                self.run_all()
                return
            if choice == "v":
                self.verify()
                continue
            self.run_step(choice)

# ---------------------------------------------------------------- ПРОВЕРКА ---

def run_check():
    ok = True
    for key in THEMES:
        tokens = build_tokens(key, "user", "/home/user", "3.12")
        for tname, tpl in TEMPLATES.items():
            out = render(tpl, tokens)
            leftovers = TOKEN_RE.findall(out)
            if leftovers:
                ok = False
                print("[ошибка] {0}/{1}: не заменены {2}".format(
                    key, tname, leftovers))
            if "{{" in out or "}}" in out:
                ok = False
                print("[ошибка] {0}/{1}: остались экранированные {{ }}".format(
                    key, tname))
        conf = render(T_I3, tokens)
        binds = re.findall(r"^bindsym\s+(\S+)", conf, re.M)
        dupes = sorted({b for b in binds if binds.count(b) > 1})
        if dupes:
            ok = False
            print("[ошибка] {0}: дубли биндингов {1}".format(key, dupes))
    if ok:
        print("Проверка пройдена: {0} шаблонов x {1} тем — OK".format(
            len(TEMPLATES), len(THEMES)))
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(
        description="Установщик Arch + i3 (v{0})".format(VERSION))
    parser.add_argument("--theme", choices=list(THEMES), default=None)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.check:
        return run_check()

    user = os.environ.get("SUDO_USER") or getpass.getuser()
    home = pwdmod.getpwnam(user).pw_dir
    theme = args.theme or next(iter(THEMES))

    if os.geteuid() != 0:
        print("Запусти через sudo: sudo python3 " + SCRIPT_NAME)
        return 1

    Installer(user, home, theme).menu()
    return 0


if __name__ == "__main__":
    sys.exit(main())
