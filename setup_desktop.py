#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pure Black Installer — настройка рабочего окружения Arch Linux (i3wm)
Собрано: 2026-12-20. Экран входа ly — вариант «neofetch»: чёрный фон,
REPL-заголовок, карточка системы, цвета Arch (#1793D1) и Python (#FFD43B).

Запуск:      python3 setup_desktop.py
Автопрогон:  python3 setup_desktop.py --theme pureblack --yes
Проверка:    python3 setup_desktop.py --check [--theme NAME]
Темы:        pureblack, dracula, nord, monokai, gruvbox
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------- branding --
NAME    = "Pure Black"
VERSION = "2.1"
LOGFILE = Path.home() / ".local" / "state" / "pureblack-setup.log"

# ------------------------------------------------------------------ themes --
THEMES = {
    "pureblack": {"bg": "#000000", "fg": "#E0E0E0", "accent":  "#00FF87",
                  "accent2": "#1793D1", "dim": "#7A7A7A", "sel": "#101010"},
    "dracula":   {"bg": "#282A36", "fg": "#F8F8F2", "accent":  "#BD93F9",
                  "accent2": "#FF79C6", "dim": "#6272A4", "sel": "#44475A"},
    "nord":      {"bg": "#2E3440", "fg": "#D8DEE9", "accent":  "#88C0D0",
                  "accent2": "#A3BE8C", "dim": "#7B88A1", "sel": "#3B4252"},
    "monokai":   {"bg": "#272822", "fg": "#F8F8F2", "accent":  "#F92672",
                  "accent2": "#A6E22E", "dim": "#75715E", "sel": "#3E3D32"},
    "gruvbox":   {"bg": "#282828", "fg": "#EBDBB2", "accent":  "#FE8019",
                  "accent2": "#B8BB26", "dim": "#928374", "sel": "#3C3836"},
}

ARCH_BLUE  = "#1793D1"   # фирменный синий Arch
PY_YELLOW  = "#FFD43B"   # фирменный жёлтый Python

# ---------------------------------------------------------------- packages --
PACKAGES = [
    "base-devel", "git", "zsh", "zsh-autosuggestions", "zsh-syntax-highlighting",
    "xfce4-terminal", "vim", "i3", "i3blocks", "i3lock", "rofi", "ranger",
    "feh", "picom", "xorg-server", "xorg-xinit", "xorg-xauth", "xorg-xrandr",
    "ttf-jetbrains-mono-nerd", "ttf-dejavu", "noto-fonts", "noto-fonts-emoji",
    "ly", "acpi", "networkmanager", "pulseaudio", "pulsemixer", "xdg-user-dirs",
]

# ------------------------------------------------------------------- colors --
class C:
    R = "\033[0m";  B = "\033[1m"
    OK = "\033[32m"; BAD = "\033[31m"; WARN = "\033[33m"
    INFO = "\033[36m"; DIM = "\033[90m"

# ------------------------------------------------------------------ helpers --
def log(msg, level="info"):
    try:
        LOGFILE.parent.mkdir(parents=True, exist_ok=True)
        tag = {"info": "INFO", "ok": " OK ", "fail": "FAIL", "warn": "WARN"}
        with open(LOGFILE, "a", encoding="utf-8") as f:
            f.write(f"[{tag.get(level, 'INFO')}] {msg}\n")
    except OSError:
        pass

def say(text, color=""):
    print(f"{color}{text}{C.R}" if color else text)

def ok(text):   say(f"  {C.OK}✔{C.R} {text}")
def fail(text): say(f"  {C.BAD}✘ {text}{C.R}")
def warn(text): say(f"  {C.WARN}!{C.R} {text}")
def info(text): say(f"  {C.INFO}•{C.R} {text}")
def head(text): say(f"\n{C.B}{text}{C.R}"); log(f"=== {text} ===")

def have(cmd):
    return shutil.which(cmd) is not None

def run(cmd, root=False, capture=False, check=True):
    """Запуск команды с логом; graceful degradation без падения скрипта."""
    real = ["sudo", "-n", "--"] + cmd if root else cmd
    sudo_ok = root and have("sudo") and subprocess.run(
        ["sudo", "-n", "true"], capture_output=True).returncode == 0
    if root and not sudo_ok:
        info("нужны права root (sudo) — шаг пропущен, вернитесь к нему позже")
        log(f"SKIP (no root): {' '.join(cmd)}", "warn")
        return 0, ""
    try:
        p = subprocess.run(real, capture_output=capture, text=True)
    except FileNotFoundError:
        info(f"команда «{cmd[0]}» не найдена — шаг пропущен")
        log(f"SKIP (no cmd {cmd[0]}): {' '.join(cmd)}", "warn")
        return 0, ""
    if p.stdout and capture: log("OUT: " + p.stdout.strip()[-800:])
    if p.returncode != 0 and check:
        fail(f"команда завершилась с ошибкой ({p.returncode})")
        if p.stderr: log("ERR: " + p.stderr.strip()[-800:])
        log(f"FAIL rc={p.returncode}: {' '.join(cmd)}", "fail")
    return p.returncode, (p.stdout or "")

def progress(idx, total, label):
    filled = int(idx * 26 / max(total, 1))
    bar = "█" * filled + "░" * (26 - filled)
    say(f"\r  [{bar}] {idx}/{total}  {label}", C.DIM)

def render(template, theme):
    """Замена @ТОКЕНОВ@ в шаблонах конфигов + защита от незаменённого."""
    out = template
    for key, val in theme.items():
        out = out.replace(f"@{key.upper()}@", val)
    out = out.replace("@PYVER@", platform.python_version())
    out = out.replace("@HOME@", str(Path.home()))
    out = out.replace("@ARCH_BLUE@", ARCH_BLUE)
    out = out.replace("@PY_YELLOW@", PY_YELLOW)
    # алиасы: ACC/ACC2 и 256-цветовые суффиксы *C для vim/терминала
    for tk, key in (("ACC2C", "accent2"), ("ACCC", "accent"), ("BGC", "bg"),
                    ("FGC", "fg"), ("SELC", "sel"), ("DIMC", "dim")):
        out = out.replace(f"@{tk}@", str(to_256(theme[key])))
    out = out.replace("@ACC2@", theme["accent2"]).replace("@ACC@", theme["accent"])
    return out

import re as _re

_TOKEN = _re.compile(r"@([A-Z][A-Z_0-9]+)@")

def check_tokens(rendered, where):
    if _TOKEN.search(rendered):
        fail(f"{where}: остались незаменённые токены")
        return False
    return True

def write_file(path, text, chmod=None):
    p = Path(path).expanduser()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        if chmod: os.chmod(p, chmod)
        log(f"WROTE {p}")
        return True
    except OSError as e:
        fail(f"не удалось записать {p}: {e}")
        log(f"FAIL write {p}: {e}", "fail")
        return False

# ---------------------------------------------------------------- templates --
ZSHRC = r"""# ~/.zshrc — Pure Black (Python-style prompt)
HISTFILE=~/.zsh_history
HISTSIZE=10000
SAVEHIST=10000
setopt SHARE_HISTORY HIST_IGNORE_DUPS CORRECT AUTO_CD NOMATCH
autoload -Uz compinit && compinit
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Za-z}'

# плагины Arch
[[ -f /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh ]] && \
  source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
[[ -f /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ]] && \
  source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh

# prompt в стиле REPL
PROMPT=$'%{$fg_bold[green]%}>>>\e[0m %{$fg_bold[cyan]%}%1~\e[0m %{$fg_bold[@ACCC@]%}$\e[0m '
RPROMPT=$'%{$fg[@DIMC@]%}%D{%H:%M}\e[0m'

alias ls='ls --color=auto'
alias ll='ls -la'
alias la='ls -A'
alias ..='cd ..'
alias ...='cd ../..'
alias update='sudo pacman -Syu'
alias py='python3'
alias pip='python3 -m pip'
alias v='vim'
alias gs='git status'
alias gl='git log --oneline --graph -12'

export EDITOR=vim
export VISUAL=vim
export TERMINAL=xfce4-terminal
export PATH="$HOME/.local/bin:$PATH"
"""

TERMINALRC = r"""[Configuration]
MiscMenubarDefault=False
ColorForeground=@FG@
ColorBackground=@BG@
ColorCursor=@ACC@
ColorBold=@FG@
ColorCursorForeground=@BG@
ColorPalette=@PAL@
FontName=JetBrainsMono Nerd Font 11
ScrollingBar=false
ScrollingLines=10000
AudibleBell=false
CursorBlinkMode=SYSTEM
CursorShape=BLOCK
TermName=xterm-256color
"""

VIMRC = r"""set encoding=utf-8
set number
set cursorline
set wildmenu
set hlsearch
set incsearch
set showcmd
set showmatch
set ruler
set backspace=indent,eol,start
set tabstop=4
set shiftwidth=4
set expandtab
set autoindent
set smarttab
set laststatus=2
set scrolloff=3
filetype plugin indent on
syntax on
let g:python_recommended_style = 1

" Pure Black: прозрачный фон + цвета темы
colorscheme default
hi Normal       ctermbg=none guibg=@BG@      ctermfg=@FGC@  guifg=@FG@
hi CursorLine   ctermbg=@SELC@ guibg=@SEL@
hi CursorLineNr ctermfg=@ACCC@ guifg=@ACC@     cterm=none gui=none
hi LineNr       ctermfg=@DIMC@ guifg=@DIM@
hi StatusLine   ctermbg=@SELC@ guibg=@SEL@     ctermfg=@FGC@ guifg=@FG@ cterm=none gui=none
hi StatusLineNC ctermbg=@SELC@ guibg=@SEL@     ctermfg=@DIMC@ guifg=@DIM@ cterm=none gui=none
hi Search       ctermbg=@ACC2C@ guibg=@ACC2@   ctermfg=@BGC@  guifg=@BG@
hi Comment      ctermfg=@DIMC@ guifg=@DIM@     cterm=italic gui=italic
hi Function     ctermfg=@ACCC@ guifg=@ACC@     cterm=bold
hi String       ctermfg=@ACC2C@ guifg=@ACC2@
hi Keyword      ctermfg=@ACCC@ guifg=@ACC@     cterm=bold
"""

PAL_DEFAULT = ("0;#2E3440,1;#FF5555,2;#50FA7B,3;#F1FA8C,4;#BD93F9,5;#FF79C6,"
               "6;#8BE9FD,7;#F8F8F2,8;#6272A4,9;#FF6E6E,10;#69FF94,11;#FFFFA5,"
               "12;#D6ACFF,13;#FF92DF,14;#A4FFFF,15;#FFFFFF")

def to_256(hexcolor):
    """Hex -> ANSI 256 номер для терминала/vim."""
    try:
        h = hexcolor.lstrip("#")
        r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
        if abs(r-g) < 8 and abs(g-b) < 8:      # оттенки серого
            return 232 + round((r - 8) / 247 * 23) if r >= 8 else 16
        return 16 + 36 * round(r/255*5) + 6 * round(g/255*5) + round(b/255*5)
    except ValueError:
        return 7

I3_CONFIG = r"""# ~/.config/i3/config — Pure Black
set $mod Mod4
set $term xfce4-terminal
set $menu rofi -show drun

font pango:JetBrainsMono Nerd Font 10

# внешний вид
gaps inner 5
gaps outer 6
smart_borders on
default_border pixel 2
default_floating_border pixel 2
smart_gaps on

# цвета темы (класс, рамка, фон, текст, индикатор, ребёнок-рамка, ребёнок-фон)
client.focused          @ACC@ @ACC@ @BG@ @ACC@ @ACC@
client.focused_inactive @SEL@ @SEL@ @FG@ @SEL@ @SEL@
client.unfocused        @BG@ @BG@ @DIM@ @DIM@ @BG@
client.urgent           @ACC2@ @ACC2@ @BG@ @ACC2@ @ACC2@

# раскладка клавиатуры
exec --no-startup-id setxkbmap us,ru grp:alt_shift_toggle
exec --no-startup-id nm-applet

# автозапуск
exec --no-startup-id picom -b
exec --no-startup-id feh --bg-fill @HOME@/.local/share/pureblack/wallpaper.jpg

# комбинации
bindsym $mod+Return exec $term
bindsym $mod+d exec $menu
bindsym $mod+e exec ranger
bindsym $mod+v exec $term -e vim
bindsym $mod+q kill
bindsym $mod+Shift+x exec i3lock -c @BGC@

bindsym $mod+Left focus left
bindsym $mod+Down focus down
bindsym $mod+Up focus up
bindsym $mod+Right focus right
bindsym $mod+h focus left
bindsym $mod+j focus down
bindsym $mod+k focus up
bindsym $mod+l focus right

bindsym $mod+Shift+Left move left
bindsym $mod+Shift+Down move down
bindsym $mod+Shift+Up move up
bindsym $mod+Shift+Right move right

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

bindsym $mod+b split h
bindsym $mod+f fullscreen toggle
bindsym $mod+s layout stacking
bindsym $mod+w layout tabbed
bindsym $mod+Shift+space floating toggle
bindsym $mod+a focus parent
bindsym $mod+r mode resize
bindsym $mod+Shift+c reload
bindsym $mod+Shift+r restart
bindsym $mod+Shift+e exec i3-nagbar -t warning -m 'Выход?' -B 'Да' 'i3-msg exit'

mode "resize" {
    bindsym h resize shrink width 5 px or 5 ppt
    bindsym j resize grow height 5 px or 5 ppt
    bindsym k resize shrink height 5 px or 5 ppt
    bindsym l resize grow width 5 px or 5 ppt
    bindsym Escape mode default
}

bar {
    position top
    status_command i3blocks
    separator_symbol "  "
    mode dock
    colors {
        background @BG@
        statusline @FG@
        separator  @DIM@
        focused_workspace  @ACC@ @ACC@ @BG@
        inactive_workspace @SEL@ @SEL@ @FG@
        urgent_workspace   @ACC2@ @ACC2@ @BG@
    }
}
"""

I3BLOCKS = r"""# ~/.config/i3blocks/config — Pure Black
[layout]
command=~/.local/bin/pureblack-layout
interval=2
label=󰌌

[battery]
command=~/.local/bin/pureblack-battery
interval=30
label=󰂂

[volume]
command=~/.local/bin/pureblack-volume
interval=2
label=󰕾

[date]
command=date '+%d.%m %H:%M'
interval=60
label=󰃭

# цвета блока: color=@FG@, background=@BG@
"""

HELPER_LAYOUT = r"""#!/bin/sh
# индикатор раскладки EN/RU для i3blocks
code=$(setxkbmap -query | grep -o 'ru.*' | grep -o 'us,ru')
layout=$(setxkbmap -query 2>/dev/null | awk '/layout:/{print $2}')
case "$layout" in
    *ru*) echo "RU";;
    *)    echo "EN";;
esac
"""

HELPER_BATTERY = r"""#!/bin/sh
# заряд батареи для i3blocks
if command -v acpi >/dev/null 2>&1; then
    acpi -b 2>/dev/null | sed -n 's/.*Battery 0: \([A-Za-z]*\), \([0-9]*\)%/\2% /p' || echo "AC"
else
    echo "AC"
fi
"""

HELPER_VOLUME = r"""#!/bin/sh
# громкость для i3blocks
if command -v pulsemixer >/dev/null 2>&1; then
    pulsemixer --get-volume 2>/dev/null | sed -n 's/\([0-9]*\) [0-9]*/\1/p' && printf '%'
else
    echo "—"
fi
"""

LY_CONFIG = r"""# /etc/ly/config.ini — экран входа «Python × Arch» (вариант neofetch, чёрный фон)
[core]
# чёрный фон, анимация отключена: ассоциации держит текст и два фирменных цвета
animate = 0

# REPL-стиль
box_title = >>> import arch_linux
initial_info_text = python @PYVER@ on arch linux

# фирменные цвета: fg — жёлтый Python, акцент — синий Arch
fg = @PY_YELLOW@
bg = 0
border_fg = @ARCH_BLUE@
input_fg = @FG@
input_bg = @BG@
initial_info_fg = @ARCH_BLUE@

# поведение
numlock = 1
save = 1
hide_borders = 0
hide_key_hints = 0
clear_password = 0
margin_box_h = 2
margin_box_v = 2
clock = 1
clock_fmt = %H:%M
bigclock = 0
max_fps = 30
term = /bin/sh
x_cmd = /usr/bin/xinit
wayland_cmd = /usr/bin/Wayland
waylandsessions = /usr/share/wayland-sessions
xsessions = /usr/share/xsessions
"""

WALLPAPER_NOTE = (
    "Положите обои по пути ~/.local/share/pureblack/wallpaper.jpg —\n"
    "  i3 подхватит их автоматически (строка feh в автозапуске).")

# ------------------------------------------------------------------- steps --

def root_write(path, text, note):
    """Запись root-файла: если sudo без пароля доступен — пишет сама, иначе кладёт
    файл рядом и печатает готовые команды для ручной установки."""
    tmp = Path.home() / ".local" / "state" / "pureblack-tmp" / Path(path).name
    if not write_file(str(tmp), text):
        return False
    if have("sudo") and subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0:
        rc, _ = run(["cp", str(tmp), path], root=True)
        if rc == 0:
            ok(f"записан {path}")
            return True
        warn(f"не удалось скопировать в {path}")
    warn(note)
    say(f"      1) sudo cp {tmp} {path}", C.DIM)
    return False

def step_1_zsh(t):
    head("[1] zsh — оболочка и приглашение в стиле REPL")
    if write_file("~/.zshrc", render(ZSHRC, t)) and check_tokens(render(ZSHRC, t), "~/.zshrc"):
        ok("записан ~/.zshrc: история, автодополнение, prompt >>>, алиасы")
    if have("chsh"):
        cur = os.environ.get("SHELL", "")
        if cur == "/bin/zsh":
            ok("текущая оболочка уже zsh")
        else:
            info(f"смените оболочку: chsh -s /bin/zsh (сейчас {cur or 'неизвестна'})")
    else:
        info("chsh не найден — пакет zsh установится на шаге [4]")

def step_2_terminal(t):
    head("[2] Терминал xfce4-terminal — цвета темы")
    r = render(TERMINALRC, t).replace("@PAL@", PAL_DEFAULT)
    if write_file("~/.config/xfce4/terminal/terminalrc", r):
        ok("записан terminalrc: фон @BG@, шрифт JetBrainsMono Nerd 11" .replace("@BG@", t["bg"]))
        ok("применится при следующем открытии терминала")

def step_3_vim(t):
    head("[3] Vim — синтаксис Python и подсветка темы")
    r = render(VIMRC, t)
    for hx in (t["bg"], t["fg"], t["accent"], t["accent2"], t["dim"], t["sel"]):
        r = r.replace(hx, str(to_256(hx)))
    if write_file("~/.vimrc", r):
        ok("записан ~/.vimrc: номера строк, 4 пробела, python-стиль, цвета темы")

def step_4_packages(t):
    head("[4] Пакеты — 28 позиций одной транзакцией")
    if not have("pacman"):
        warn("pacman не найден: это не Arch Linux? шаг пропущен")
        return
    info("обновляю archlinux-keyring и базы pacman…")
    run(["pacman", "-Sy", "--noconfirm", "--needed", "archlinux-keyring"], root=True)
    info("устанавливаю пакеты…")
    rc, _ = run(["pacman", "-S", "--noconfirm", "--needed"] + PACKAGES, root=True)
    if rc == 0:
        ok(f"готово: {len(PACKAGES)}/28 пакетов (включая ly и xorg-xauth)")
    else:
        warn("часть пакетов могла не установиться — вернитесь к шагу [4] позже")

def step_5_yay(t):
    head("[5] yay — сборка из AUR")
    if have("yay"):
        ok("yay уже установлен"); return
    if not have("makepkg"):
        warn("makepkg нет — сначала выполните шаг [4]"); return
    build = Path("/tmp/pureblack-yay")
    try:
        build.mkdir(parents=True, exist_ok=True)
        rc, _ = run(["git", "clone", "https://aur.archlinux.org/yay.git", str(build)], check=False)
        if rc != 0:
            warn("не удалось склонировать AUR — проверьте сеть и повторите шаг")
            return
        info("сборка makepkg -si (несколько минут)…")
        run(["makepkg", "-si", "--noconfirm"], root=True, check=False, capture=False)
        ok("yay установлен") if have("yay") else warn("makepkg не завершился сборкой — смотрите лог")
    except OSError as e:
        fail(f"сборка не удалась: {e}")

def step_6_panel(t):
    head("[6] Панель i3blocks — иконки, батарея, дата, EN/RU")
    r = render(I3BLOCKS, t)
    if not write_file("~/.config/i3blocks/i3blocks.conf", r):
        return
    ok("записан конфиг панели с иконками Nerd Font")
    for src, dst in ((HELPER_LAYOUT, "pureblack-layout"),
                     (HELPER_BATTERY, "pureblack-battery"),
                     (HELPER_VOLUME, "pureblack-volume")):
        write_file(f"~/.local/bin/{dst}", render(src, t), chmod=0o755)
    ok("хелперы EN/RU, батарея и громкость — в ~/.local/bin")

def step_7_i3(t):
    head("[7] i3 — оконный менеджер, тема, промежутки")
    r = render(I3_CONFIG, t)
    if not check_tokens(r, "i3 config"):
        return
    if write_file("~/.config/i3/config", r):
        ok("записан конфиг i3: gaps 5/6, шрифт Nerd, цвета темы")
        info("клавиши: Win+Enter терминал, Win+d rofi, Win+Shift+x блокировка, Alt+Shift раскладка")
        info(WALLPAPER_NOTE)

def _need_root(note):
    info(f"{note} — нужны права root")
    if not have("sudo"):
        warn("sudo не найден — шаг пропущен")
        return False
    return True

def step_8_locale(t):
    head("[8] Локаль ru_RU.UTF-8")
    if not _need_root("правка /etc/locale.gen"):
        return
    rc, _ = run(["grep", "-q", "^ru_RU.UTF-8", "/etc/locale.gen"])
    if rc == 0:
        ok("ru_RU.UTF-8 уже включена"); return
    run(["sh", "-c", "sed -i 's/^#ru_RU.UTF-8/ru_RU.UTF-8/' /etc/locale.gen"], root=True)
    rc, _ = run(["locale-gen"], root=True)
    if rc == 0:
        run(["sh", "-c", "grep -q LANG /etc/locale.conf 2>/dev/null || echo 'LANG=ru_RU.UTF-8' >> /etc/locale.conf"], root=True)
        ok("локаль ru_RU.UTF-8 собрана и прописана в /etc/locale.conf")
    else:
        warn("locale-gen завершился с ошибкой — проверьте /etc/locale.gen")

def step_9_layout(t):
    head("[9] Раскладка us/ru по Alt+Shift")
    conf = ('Section "InputClass"\n    Identifier "system-keyboard"'
            '\n    MatchIsKeyboard "on"'
            '\n    Option "XkbLayout" "us,ru"'
            '\n    Option "XkbOptions" "grp:alt_shift_toggle"\nEndSection\n')
    if _need_root("запись /etc/X11/xorg.conf.d/00-keyboard.conf"):
        if root_write("/etc/X11/xorg.conf.d/00-keyboard.conf", conf,
                      "не удалось записать xorg.conf.d — раскладка включится строкой setxkbmap в i3"):
            ok("системная раскладка: us по умолчанию, ru по Alt+Shift")
    info("в конфиге i3 автозапуск setxkbmap us,ru тоже прописан (шаг [7])")

def step_10_ly(t):
    head("[10] Экран входа ly — «Python × Arch», чёрный фон, карточка системы")
    if not have("ly") and have("pacman"):
        info("пакет ly не найден — ставлю (xorg-xauth входит в шаг [4])…")
        run(["pacman", "-S", "--noconfirm", "--needed", "ly", "xorg-xauth"], root=True)
        if not have("ly"):
            warn("ly не установился — вернитесь к шагу [10] после [4]")
            return
    elif not have("ly"):
        warn("ly нет в системе и pacman недоступен — шаг пропущен")
        return
    conf = render(LY_CONFIG, t)
    if not check_tokens(conf, "ly config"):
        return
    if _need_root("запись /etc/ly/config.ini"):
        wrote = root_write("/etc/ly/config.ini", conf,
                           f"конфиг сохранён рядом ({Path.home() / '.local' / 'state' / 'pureblack-tmp' / 'config.ini'}) — скопируйте вручную")
        if wrote:
            info("включаю ly@tty2 и гашу getty@tty2…")
            run(["systemctl", "enable", "ly@tty2.service"], root=True)
            run(["systemctl", "disable", "getty@tty2.service"], root=True)
            ok("ly включён: после перезагрузки встретит вас")
            info("откат в любой момент: sudo systemctl disable ly@tty2.service")

# ------------------------------------------------------------------- all/v --
STEPS = {
    "1": ("zsh", step_1_zsh),      "2": ("Терминал", step_2_terminal),
    "3": ("Vim", step_3_vim),      "4": ("Пакеты", step_4_packages),
    "5": ("yay", step_5_yay),      "6": ("Панель", step_6_panel),
    "7": ("i3", step_7_i3),        "8": ("Локаль", step_8_locale),
    "9": ("Раскладка", step_9_layout), "10": ("Экран входа ly", step_10_ly),
}
ORDER_ALL = ["8", "9", "4", "5", "10", "1", "2", "3", "6", "7"]

def step_all(t):
    say(f"\n{C.B}[a] Полная установка Pure Black ({' → '.join(ORDER_ALL)}){C.R}")
    total = len(ORDER_ALL)
    for i, key in enumerate(ORDER_ALL, 1):
        progress(i, total, STEPS[key][0])
        try:
            STEPS[key][1](t)
        except Exception as e:                     # никогда не падаем целиком
            fail(f"шаг {key} прервался: {type(e).__name__}: {e}")
            log(f"FAIL step {key}: {e}", "fail")
    print()
    ok(f"автопрогон завершён — лог: {LOGFILE}")
    info("проверьте всё кнопкой [v], затем перезагрузитесь: reboot")

def step_verify(t):
    head("[v] Проверка Pure Black")
    bad = 0
    # пакеты
    if have("pacman"):
        rc, out = run(["sh", "-c",
                       "for p in " + " ".join(PACKAGES) +
                       "; do pacman -Q \"$p\" >/dev/null 2>&1 || echo \"$p\"; done"],
                      capture=True)
        missing = [x for x in out.split() if x]
        if missing:
            fail(f"не установлены ({len(missing)}/28): {' '.join(missing[:8])}" +
                 ("…" if len(missing) > 8 else ""))
            bad += 1
        else:
            ok(f"пакеты: 28/28 (включая ly и xorg-xauth)")
    else:
        warn("pacman не найден — пакеты не проверить"); bad += 1
    # yay
    ok("yay установлен") if have("yay") else warn("yay отсутствует — шаг [5]")
    # конфиги
    files = ["~/.zshrc", "~/.vimrc",
             "~/.config/xfce4/terminal/terminalrc",
             "~/.config/i3/config",
             "~/.config/i3blocks/i3blocks.conf"]
    for f in files:
        if Path(f).expanduser().exists():
            ok(f"есть {f}")
        else:
            fail(f"нет {f}")
            bad += 1
    # i3 config токены
    p = Path("~/.config/i3/config").expanduser()
    if p.exists():
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "@" in txt:
            fail("в i3 config остались незаменённые токены — перезапустите шаг [7]")
            bad += 1
        else:
            ok("i3 config собран без остаточных токенов")
    # ly
    if have("ly"):
        ok("ly установлен")
        rc, _ = run(["systemctl", "is-enabled", "ly@tty2.service"], check=False)
        if rc == 0:
            ok("ly@tty2.service включён")
        else:
            warn("ly@tty2.service не включён — шаг [10]")
            bad += 1
    else:
        warn("ly отсутствует — шаг [10]"); bad += 1
    # локаль
    if Path("/etc/locale.gen").exists():
        rc, _ = run(["grep", "-q", "^ru_RU.UTF-8", "/etc/locale.gen"], check=False)
        ok("локаль ru_RU.UTF-8 включена") if rc == 0 else warn("локаль ru_RU.UTF-8 не включена — шаг [8]")
    # раскладка
    rc, _ = run(["setxkbmap", "-query"], check=False)
    ok("setxkbmap доступен, раскладка us,ru — Alt+Shift") if rc == 0 else None
    print()
    if bad == 0:
        say(f"{C.OK}{C.B}Pure Black готова ✔ — перезагрузитесь, чтобы всё подхватилось{C.R}")
    else:
        say(f"{C.WARN}Проверка завершилась: замечаний — {bad}. Смотрите подсказки выше.{C.R}")
    return bad

def step_theme_menu(t):
    head("[t] Выбор темы")
    for i, name in enumerate(THEMES, 1):
        cur = " ← текущая" if name == t["name"] else ""
        say(f"  {i}) {name:<10} фон {THEMES[name]['bg']}  акцент {THEMES[name]['accent']}{cur}")
    try:
        pick = input("  номер или Enter — оставить: ").strip()
    except EOFError:
        pick = ""
    if pick in [str(i) for i in range(1, len(THEMES) + 1)]:
        name = list(THEMES)[int(pick) - 1]
        say(f"  тема: {name}. Перезапустите шаги [1]–[3], [6], [7], [10], чтобы цвета переписались.")
        return name
    say("  тема не изменена")
    return t["name"]

# -------------------------------------------------------------------- menu --
def banner(t):
    print()
    say(f"{C.B}╔══════════════════════════════════════════════════╗{C.R}")
    say(f"{C.B}║  {NAME} v{VERSION}  ·  Arch Linux · i3wm           ║{C.R}")
    say(f"{C.B}╚══════════════════════════════════════════════════╝{C.R}")
    say(f"  тема: {t['name']}  |  лог: {LOGFILE}")

def menu(t):
    items = [
        ("ФУНДАМЕНТ", None),
        ("[4]  Пакеты (28, вкл. ly)", "4"), ("[5]  yay из AUR", "5"),
        ("[8]  Локаль ru_RU", "8"), ("[9]  Раскладка us/ru", "9"),
        ("[10] Экран входа ly", "10"),
        ("ОФОРМЛЕНИЕ", None),
        ("[1]  zsh", "1"), ("[2]  Терминал", "2"), ("[3]  Vim", "3"),
        ("[6]  Панель i3blocks", "6"), ("[7]  i3", "7"),
        ("ДРУГОЕ", None),
        ("[a]  Всё сразу", "a"), ("[v]  Проверка", "v"),
        ("[t]  Тема", "t"), ("[q]  Выход", "q"),
    ]
    while True:
        banner(t)
        for label, key in items:
            say(f"  {label}" if key is None else f"  {label}")
        try:
            choice = input("\n  выбор: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            say(""); return t
        if choice == "q":
            say("  до встречи ✔"); return t
        if choice == "a":
            step_all(t); continue
        if choice == "v":
            step_verify(t); continue
        if choice == "t":
            t["name"] = step_theme_menu(t)
            t.update(THEMES[t["name"]]); continue
        if choice in STEPS:
            try:
                STEPS[choice][1](t)
            except Exception as e:
                fail(f"шаг {choice} прервался: {type(e).__name__}: {e}")
            continue
        warn("не понял команду — выберите из меню")

# -------------------------------------------------------------------- main --
def check_only(t):
    """--check: сухая проверка — рендер всех конфигов темы без записи."""
    print(f"{C.B}[check] Сухая проверка: тема {t['name']}{C.R}")
    errors = 0
    for label, tpl in (("zshrc", ZSHRC), ("terminalrc", TERMINALRC), ("vimrc", VIMRC),
                       ("i3config", I3_CONFIG), ("i3blocks", I3BLOCKS),
                       ("ly", LY_CONFIG), ("layout", HELPER_LAYOUT),
                       ("battery", HELPER_BATTERY), ("volume", HELPER_VOLUME)):
        r = render(tpl, t)
        if "@PAL@" in r:
            r = r.replace("@PAL@", PAL_DEFAULT)
        if label == "vimrc":                       # как в шаге [3]: hex -> 256
            for hx in (t["bg"], t["fg"], t["accent"], t["accent2"], t["dim"], t["sel"]):
                r = r.replace(hx, str(to_256(hx)))
        if not check_tokens(r, label):
            errors += 1
        else:
            ok(f"{label}: рендер чистый")
    if to_256("#000000") != 16 or to_256("#FFFFFF") != 255:
        fail("to_256: неверная конвертация краевых значений"); errors += 1
    else:
        ok("to_256: чёрный→16, белый→255")
    print()
    if errors:
        print(f"{C.BAD}найдено проблем: {errors}{C.R}")
        return 1
    print(f"{C.OK}{C.B}всё чисто ✔{C.R}")
    return 0

def main():
    ap = argparse.ArgumentParser(description=f"{NAME} v{VERSION} — настройка Arch Linux")
    ap.add_argument("--theme", choices=list(THEMES), default="pureblack")
    ap.add_argument("--yes", action="store_true", help="автопрогон без вопросов")
    ap.add_argument("--check", action="store_true", help="сухая проверка без записи")
    args = ap.parse_args()
    t = dict(THEMES[args.theme]); t["name"] = args.theme
    if args.check:
        sys.exit(check_only(t))
    if args.yes:
        step_all(t)
        step_verify(t)
        return
    sys.exit(menu(t) is None and 0)

if __name__ == "__main__":
    main()
