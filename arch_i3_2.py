#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
arch_full_setup.py — финальный установщик «Red Terminal» для Arch Linux + i3.
Один запуск ставит и применяет ВСЁ:

  1. Пакеты (i3, терминал, vim, zsh, ranger, шрифт Nerd, pipewire, NetworkManager…)
  2. i3: бар СВЕРХУ с пилюлями, воркспейсы с иконками, зазоры 4px, рамки 1px, красный акцент
  3. py_status.py: статус-бар с КЛИКАМИ (звук ±5%, мьют, htop, nmtui, раскладка, уведомления)
  4. vim: автодополнение jedi (подсказки при наборе), автоскобки, F5/F8, красная тема
  5. xfce4-terminal: чёрный фон, белый текст, красный курсор, палитра Darcula
  6. zsh: powerline-промпт, поиск по истории, алиасы install/upgrade/remove/search
  7. Змея в баре загрузки pacman (snakebar, стили snake/blocks/dots)
  8. ranger: превью картинок, открытие feh/zathura/mpv/vim, схема archred
  9. Обои, fastfetch, xinitrc, сервисы

Запуск:  sudo python3 arch_full_setup.py
Далее:  reboot  →  startx  (или login через ly)
"""

import os
import sys
import shutil
import subprocess
import pwd
import time

RED   = "#ff4444"
GOLD  = "#ffc66d"
TXT   = "#c8c8c8"
DIM   = "#808080"

BANNER = r"""
  ____                       _____                      _
 |  _ \ ___ _ __ ___  ___   |_   _|__  __ _ _ __ ___  (_)_ __
 | |_) / _ \ '__/ __|/ _ \    | |/ _ \/ _` | '_ ` _ \ | | '_ \
 |  _ <  __/ |  \__ \ (_) |   | |  __/ (_| | | | | | || | | | |
 |_| \_\___|_|  |___/\___/    |_|\___|\__,_|_| |_| |_||_|_| |_|
              Arch + i3 · Red Terminal · final build
"""

def cprint(tag, text, color="255;68;68"):
    print(f"\033[38;2;{color}m{tag}\033[0m \033[97m{text}\033[0m")

def step(n, total, text):
    print(f"\n\033[38;2;255;68;68m[{n}/{total}]\033[0m \033[97m{text}\033[0m")

def real_user():
    """Определяем настоящего пользователя, даже если запущено через sudo."""
    name = os.environ.get("SUDO_USER")
    if name and name != "root":
        e = pwd.getpwnam(name)
        return e.pw_uid, e.pw_gid, e.pw_dir
    e = pwd.getpwuid(os.getuid())
    return e.pw_uid, e.pw_gid, e.pw_dir

def write(path, content, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    os.chmod(path, mode)

def chown_path(path, uid, gid):
    try:
        os.chown(path, uid, gid)
    except OSError:
        pass
    d = os.path.dirname(os.path.abspath(path))
    while d and d != "/":
        try:
            os.chown(d, uid, gid)
        except OSError:
            pass
        d = os.path.dirname(d)

def run(cmd, quiet=False):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True)
    if not quiet and r.returncode != 0:
        print(r.stderr or r.stdout)
    return r

# ----------------------------------------------------------------------------
# ПАКЕТЫ
# ----------------------------------------------------------------------------
PACKAGES = [
    # рабочий стол
    "i3", "dmenu", "picom", "feh", "xorg-server", "xorg-xinit", "xorg-xrandr",
    # терминал и шелл
    "xfce4-terminal", "zsh", "zsh-completions",
    # vim + автодополнение jedi
    "vim", "python-jedi", "vim-jedi",
    # файловый менеджер и просмотр файлов
    "ranger", "w3m", "feh", "zathura", "zathura-pdf-mupdf",
    "mpv", "ffmpegthumbnailer", "poppler",
    # статус-бар и уведомления
    "dunst", "libnotify",
    # аудио и сеть
    "pipewire", "pipewire-pulse", "wireplumber", "networkmanager",
    # прочее
    "ttf-jetbrains-mono-nerd", "fastfetch", "htop", "git", "python", "python-pip",
]

def install_packages():
    r = run(["pacman", "-Sy", "--noconfirm", "--needed"] + PACKAGES)
    if r.returncode != 0:
        print(r.stdout[-4000:])
        print(r.stderr[-2000:])
        sys.exit("Не удалось установить пакеты. Проверь зеркало (pacman -Sy).")

# ----------------------------------------------------------------------------
# КОНФИГ I3 — Red Terminal
# ----------------------------------------------------------------------------
I3_CONFIG = """# Red Terminal — i3 config
set $red #ff4444
set $gold #ffc66d
set $bg #1a1a1a
set $grey #3a3a3a
font pango:JetBrainsMono Nerd Font 9
default_orientation auto
for_window [class="^.*"] border pixel 1
gaps inner 4
gaps outer 4
hide_edge_borders smart
exec_always --no-startup-id dunst
exec_always --no-startup-id picom -b
exec_always --no-startup-id ~/.config/i3/wallpaper.sh
exec_always --no-startup-id systemctl --user start pipewire pipewire-pulse wireplumber

set $mod Mod4
bindsym $mod+Return exec xfce4-terminal
bindsym $mod+d exec --no-startup-id dmenu_run -fn 'JetBrainsMono Nerd Font 9' -nb '#000000' -nf '#c8c8c8' -sb '#ff4444' -sf '#000000'
bindsym $mod+e exec --no-startup-id xfce4-terminal -e ranger
bindsym $mod+b exec firefox
bindsym $mod+l exec i3lock -c 000000
bindsym Print exec --no-startup-id scrot ~/ Pictures/screenshot_%Y%m%d_%H%M%S.png
bindsym $mod+Shift+c reload
bindsym $mod+Shift+r restart
bindsym $mod+Shift+e exec "i3-nagbar -t warning -m 'Выйти из i3?' -b 'Да' 'i3-msg exit'"
bindsym $mod+v split toggle
bindsym $mod+f fullscreen toggle
bindsym $mod+s layout stacking
bindsym $mod+w layout tabbed
bindsym $mod+Shift+space floating toggle
bindsym $mod+space focus mode_toggle
bindsym $mod+a focus parent
bindsym $mod+h focus left
bindsym $mod+j focus down
bindsym $mod+k focus up
bindsym $mod+l focus right
bindsym $mod+Shift+h move left
bindsym $mod+Shift+j move down
bindsym $mod+Shift+k move up
bindsym $mod+Shift+l move right
bindsym $mod+r mode "resize"
mode "resize" {
    bindsym h resize shrink width 10 px or 10 ppt
    bindsym j resize grow height 10 px or 10 ppt
    bindsym k resize shrink height 10 px or 10 ppt
    bindsym l resize grow width 10 px or 10 ppt
    bindsym Return mode "default"
    bindsym Escape mode "default"
}

# воркспейсы с иконками: 1 терминал, 2 код, 3 браузер, 4 музыка, 5 чат, 6 файлы, 7 редактор, 8 прочее
__WORKSPACES__

bar {
    position top
    status_command python3 ~/.config/i3/py_status.py
    height 26
    separator_symbol ""
    font pango:JetBrainsMono Nerd Font 9
    workspace_buttons yes
    colors {
        background #000000
        statusline #c8c8c8
        separator  #000000
        focused_workspace  #ff4444 #ff4444 #000000
        active_workspace   #2b2b2b #2b2b2b #c8c8c8
        inactive_workspace #000000 #000000 #808080
        urgent_workspace   #ffc66d #ffc66d #000000
    }
}

client.focused          #ff4444 #1a1a1a #ffffff #ff4444 #ff4444
client.focused_inactive #2b2b2b #1a1a1a #c8c8c8 #2b2b2b #2b2b2b
client.unfocused        #2b2b2b #000000 #808080 #2b2b2b #2b2b2b
client.urgent           #ffc66d #1a1a1a #000000 #ffc66d #ffc66d
"""

def build_i3_config():
    icons = {1: "", 2: "", 3: "", 4: "", 5: "", 6: "", 7: "", 8: ""}
    lines = []
    names = {1: "1 ", 2: "2 ", 3: "3 ", 4: "4 ", 5: "5 ", 6: "6 ", 7: "7 ", 8: "8 "}
    for n in range(1, 9):
        ws = names[n]
        lines.append(f'set $ws{n} "{ws}"')
    lines.append("")
    for n in range(1, 9):
        lines.append(f'bindsym $mod+{n} workspace $ws{n}')
        lines.append(f'bindsym $mod+Shift+{n} move container to workspace $ws{n}')
    return "\n".join(lines)

# ----------------------------------------------------------------------------
# СТАТУС-БАР py_status.py — пилюли + клики
# ----------------------------------------------------------------------------
PY_STATUS = r"""#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Статус-бар Red Terminal: пилюли, иконки Nerd Font, клики.
import json, os, subprocess, sys, time

PILL="#2b2b2b"; RED="#ff4444"; GOLD="#ffc66d"; TXT="#c8c8c8"; DIM="#808080"; BLACK="#000000"
FONT="JetBrainsMono Nerd Font 9"
MW = {"cpu":46,"mem":46,"vol":40,"net":60,"kbd":30,"bat":40,"clock":58}

def esc(s):
    return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def pill(name, icon, text, icon_color=RED, text_color=None, mw=None):
    text_color = text_color or TXT
    t = f' <span foreground="{icon_color}">{icon}</span> <span foreground="{text_color}">{esc(text)}</span> '
    return json.dumps({
        "full_text": t, "name": name, "separator": False, "separator_block_width": 4,
        "background": PILL, "border": "#000000", "border_left": 0, "border_right": 0,
        "border_top": 0, "border_bottom": 0, "min_width": mw or MW.get(name, 50),
        "align": "center", "markup": "pango",
    })

def clock_pill(name, icon, text):
    return json.dumps({
        "full_text": f" {icon} {esc(text)} ", "name": name, "separator": False,
        "separator_block_width": 0, "background": RED, "color": BLACK,
        "border": "#000000", "border_top": 0, "border_bottom": 0,
        "min_width": MW["clock"], "align": "center", "markup": "pango",
    })

prev_cpu = None
def cpu_load():
    global prev_cpu
    with open("/proc/stat") as f:
        parts = f.readline().split()[1:]
    vals = list(map(int, parts))
    total = sum(vals); idle = vals[3] + vals[4]
    if prev_cpu is None:
        prev_cpu = (total, idle); return 0
    dt = total - prev_cpu[0]; di = idle - prev_cpu[1]
    prev_cpu = (total, idle)
    return int(100 * (dt - di) / dt) if dt > 0 else 0

def mem_gb():
    for line in open("/proc/meminfo"):
        if line.startswith("MemTotal:"): total = int(line.split()[1])
        if line.startswith("MemAvailable:"): avail = int(line.split()[1])
    return (total - avail) / 1024 / 1024

def volume():
    try:
        r = subprocess.run(["pactl", "get-sink-mute", "@DEFAULT_SINK@"], capture_output=True, text=True, timeout=2)
        muted = "yes" in r.stdout
        r2 = subprocess.run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], capture_output=True, text=True, timeout=2)
        pct = r2.stdout.split("/")[0].strip().replace("%", "")
        if muted: return None, 0
        return int(pct), int(pct)
    except Exception:
        return -1, 0  # звук недоступен — серый блок

def net_name():
    try:
        for dev in sorted(os.listdir("/sys/class/net")):
            if dev == "lo": continue
            try:
                if open(f"/sys/class/net/{dev}/operstate").read().strip() == "up":
                    r = subprocess.run(["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"],
                                       capture_output=True, text=True, timeout=2)
                    for line in r.stdout.splitlines():
                        if line.startswith("yes:"):
                            return "wlan", line.split("yes:", 1)[1] or dev
                    return ("eth", dev) if dev.startswith(("eth", "en")) else ("wlan", dev)
            except OSError:
                pass
    except Exception:
        pass
    return None, None

def layout():
    try:
        r = subprocess.run(["setxkbmap", "-query"], capture_output=True, text=True, timeout=2)
        for line in r.stdout.splitlines():
            if line.startswith("layout:"):
                lay = line.split(":", 1)[1].strip()
                return "ru" if "ru" in lay else "us"
    except Exception:
        pass
    return "us"

def battery():
    for base in ("/sys/class/power_supply/BAT0", "/sys/class/power_supply/BAT1"):
        try:
            cap = int(open(f"{base}/capacity").read().strip())
            st = open(f"{base}/status").read().strip()
            return cap, st
        except OSError:
            pass
    return None, None

def notify(title, text):
    subprocess.Popen(["notify-send", "-u", "normal", title, text],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def handle_click(line):
    try:
        ev = json.loads(line)
        name = ev.get("name", ""); btn = ev.get("button", 1)
    except Exception:
        return
    def sh(cmd):
        subprocess.Popen(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if name == "vol":
        if btn == 1: sh("pactl set-sink-mute @DEFAULT_SINK@ 0 && pactl set-sink-volume @DEFAULT_SINK@ +5%")
        elif btn == 3: sh("pactl set-sink-mute @DEFAULT_SINK@ toggle")
        elif btn == 4: sh("pactl set-sink-volume @DEFAULT_SINK@ +5%")
        elif btn == 5: sh("pactl set-sink-volume @DEFAULT_SINK@ -5%")
    elif name in ("cpu", "mem") and btn == 1:
        sh("xfce4-terminal -e htop")
    elif name == "net" and btn == 1:
        sh("xfce4-terminal -e nmtui")
    elif name == "kbd" and btn == 1:
        sh("setxkbmap -option && setxkbmap $(setxkbmap -query | grep layout | awk '{print $2}')")
        sh('setxkbmap -option grp:alt_shift_toggle "$(setxkbmap -query | grep layout | sed "s/layout://;s/ //g")"')
    elif name == "bat" and btn == 1:
        cap, st = battery()
        if cap is not None: notify("Батарея", f"{cap}% · {st}")
    elif name == "clock" and btn == 1:
        notify("Сейчас", time.strftime("%A, %d %B %Y · %H:%M:%S"))
    # после клика сразу перерисовать
    main_loop_once()

def emit():
    blocks = []
    load = cpu_load(); blocks.append(pill("cpu", "", f"{load}%"))
    blocks.append(pill("mem", "", f"{mem_gb():.1f}G"))
    vol, pct = volume()
    if vol == -1:
        blocks.append(pill("vol", "", "—", icon_color=DIM))
    elif vol is None:
        blocks.append(pill("vol", "", "0", icon_color=DIM))
    else:
        blocks.append(pill("vol", "", f"{pct}"))
    kind, name = net_name()
    if kind == "wlan": blocks.append(pill("net", "", name or "wifi"))
    elif kind == "eth": blocks.append(pill("net", "", name or "eth"))
    else: blocks.append(pill("net", "", "нет сети", icon_color=DIM))
    blocks.append(pill("kbd", "", layout()))
    cap, st = battery()
    if cap is not None:
        ic = "" if st == "Charging" else ("", "#ff4444") if cap < 20 else ""
        blocks.append(pill("bat", ic[0], f"{cap}%", icon_color=ic[1]))
    blocks.append(clock_pill("clock", "", time.strftime("%H:%M")))
    print("[" + ",".join(blocks) + "]", flush=True)

def main_loop_once():
    emit()

if __name__ == "__main__":
    if not sys.stdin.isatty() or True:
        # обычный поток: вечный цикл; клики приходят по stdin как JSON-строки
        emit()
        while True:
            line = sys.stdin.readline()
            if not line:
                time.sleep(1); emit(); continue
            if line.strip():
                handle_click(line)
"""

VIMRC = r"""set nocompatible
filetype plugin on
filetype indent on
syntax on
set encoding=utf-8
set number relativenumber
set cursorline
set showmatch
set matchpairs+=<:>
set hlsearch incsearch smartcase
set tabstop=4 shiftwidth=4 expandtab softtabstop=4 smarttab autoindent
set backspace=2
set wildmenu
set laststatus=2
set ruler
set scrolloff=5
highlight CursorLine ctermbg=236 guibg=#1e1e1e
highlight CursorLineNr ctermfg=red guifg=#ff4444
highlight StatusLine ctermfg=white ctermbg=darkred guifg=#ffffff guibg=#8b0000
highlight MatchParen ctermfg=yellow guifg=#ffc66d ctermbg=238 guibg=#3a3a3a
highlight Comment ctermfg=grey guifg=#808080
highlight String ctermfg=darkyellow guifg=#ffc66d
highlight Number ctermfg=blue guifg=#68a4e8

" ---- автодополнение jedi (Python) ----
autocmd FileType python setlocal omnifunc=jedi#completions
let g:jedi#completions_enabled = 0
let g:jedi#auto_initialization = 1
let g:jedi#show_call_signatures = "2"
let g:jedi#smart_auto_mappings = 1

" автопоявление подсказок при наборе: буквы, _ и точка
let g:py_auto_popup = 1
function! PySmartComplete()
    if !g:py_auto_popup || &filetype !=# 'python'
        return
    endif
    let l:col = col('.') - 2
    if l:col >= 0
        let l:prev = getline('.')[l:col]
        if (v:char =~ '[a-zA-Z_]') && (l:prev =~ '\k' || l:prev ==# '.')
            let g:py_auto_popup = 0
            call feedkeys("\<C-x>\<C-o>", 'n')
            call timer_start(80, {-> extend(g:, {'py_auto_popup': 1})})
        endif
    endif
endfunction
autocmd InsertCharPre * call PySmartComplete()
inoremap <expr> <CR> pumvisible() ? "\<C-y>" : "\<C-g>u\<CR>"
inoremap <expr> <Tab> pumvisible() ? "\<C-n>" : "\<Tab>"
inoremap <expr> <S-Tab> pumvisible() ? "\<C-p>" : "\<S-Tab>"
autocmd CursorMovedI * if pumvisible() == 0 && &filetype=='python' | pclose | endif

" ---- автоскобки и кавычки ----
inoremap ( ()<Left>
inoremap [ []<Left>
inoremap { {}<Left>
inoremap " ""<Left>
inoremap ' ''<Left>
inoremap <expr> ) strpart(getline('.'), col('.')-1, 1) == ")" ? "\<Right>" : ")"
inoremap <expr> ] strpart(getline('.'), col('.')-1, 1) == "]" ? "\<Right>" : "]"
inoremap <expr> } strpart(getline('.'), col('.')-1, 1) == "}" ? "\<Right>" : "}"
inoremap <expr> " strpart(getline('.'), col('.')-1, 1) == '"' ? "\<Right>" : '"'
inoremap <expr> ' strpart(getline('.'), col('.')-1, 1) == "'" ? "\<Right>" : "'"
inoremap <expr> <CR> strpart(getline('.'), col('.')-1, 2) =~ '()\|\[\]\|{}' ? "\<CR>\<Esc>O" : "\<CR>"
inoremap <expr> <BS> strpart(getline('.'), col('.')-2, 2) =~ '()\|\[\]\|{}' ? "\<BS>\<BS>" : "\<BS>"

" ---- запуск и проверка ----
nnoremap <F5> :w<CR>:term python3 %<CR>
autocmd FileType python compiler python

" ---- статус-бар ----
set statusline=%F\ %y\ %l:%c\ %p%%
"""

WALLPAPER_SH = r"""#!/bin/sh
# Обои Red Terminal: python_neon_wall, иначе чёрный фон
if [ -f "$HOME/wallpapers/python_neon_wall.png" ]; then
    feh --bg-fill "$HOME/wallpapers/python_neon_wall.png"
elif [ -f "$HOME/.config/i3/wallpaper.png" ]; then
    feh --bg-fill "$HOME/.config/i3/wallpaper.png"
else
    xsetroot -solid "#000000"
fi
"""

XINITRC = """#!/bin/sh
exec i3
"""

FASTFETCH = r"""{
  "$schema": "https://github.com/fastfetch-cli/fastfetch/raw/dev/doc/json_schema.json",
  "logo": { "type": "small", "padding": { "top": 1 } },
  "display": {
    "color": { "keys": "red", "title": "white" },
    "separator": "  "
  },
  "modules": ["os", "kernel", "wm", "shell", "terminal", "cpu", "memory", "disk", "localip"]
}
"""

TERMINALRC = """[Configuration]
ColorForeground=#ffffff
ColorBackground=#000000
ColorCursor=#ff4444
ColorCursorUseDefault=FALSE
ColorPalette=#000000;#ff5555;#a8cc8c;#ffc66d;#68a4e8;#c65bd8;#4ec9d1;#c8c8c8;#555555;#ff7777;#b8e08c;#ffd987;#88b8f0;#d888e8;#74dbe6;#e8e8e8
FontName=JetBrainsMono Nerd Font 10
ScrollingBar=TERMINAL_SCROLLBAR_NONE
ScrollingLines=10000
HideMenubar=TRUE
HideToolbar=TRUE
MiscMouseAutohide=TRUE
MiscCopyOnSelect=TRUE
MiscCursorBlinks=TRUE
MiscCursorShape=TERMINAL_CURSOR_SHAPE_IBEAM
ShortcutsNoMenu=TRUE
ShortcutsNoToolbar=TRUE
MiscMenubarDefault=FALSE
"""

ZSHRC = r"""# Red Terminal zsh
autoload -U colors && colors
colors
setopt PROMPT_SUBST autocd histignorealldups sharehistory interactivecomments
HISTFILE=$HOME/.zsh_history
HISTSIZE=10000
SAVEHIST=10000

# поиск по истории: вверх/вниз ищут команду, начинающуюся с набранного
autoload -Uz up-line-or-beginning-search down-line-or-beginning-search
zle -N up-line-or-beginning-search
zle -N down-line-or-beginning-search
bindkey '^[[A' up-line-or-beginning-search
bindkey '^[[B' down-line-or-beginning-search

# цветной ls и grep
alias ls='ls --color=auto -F'
alias ll='ls -lah --color=auto'
alias grep='grep --color=auto'
alias ..='cd ..'
alias ...='cd ../..'
alias cls='clear'
alias py='python3'
alias v='vim'

# ---- pacman через snakebar (змея) ----
pac()     { snakebar "$@"; }
install() { snakebar -S "$@"; }
upgrade() { snakebar -Syu; }
update()  { snakebar -Sy; }
remove()  { snakebar -Rns "$@"; }
search()  { pacman -Ss "$@"; }
paclean() { snakebar -Sc; }

# ---- powerline-промпт Red Terminal ----
__git_branch() {
    local b=$(git symbolic-ref --short HEAD 2>/dev/null) || return
    printf '  %s' "$b"
}
__venv() {
    [ -n "$VIRTUAL_ENV" ] && printf '  %s' "$(basename $VIRTUAL_ENV)"
}
PROMPT='%F{red} %{USERNAME}%f %F{white}  %F{reset}%3~%F{yellow}$(__git_branch)%F{magenta}$(__venv) %F{red} ❯%f '
RPROMPT='%(?..%F{red} ✘ %?%f)'
setopt promptsubst
"""

BASHRC_APPEND = """
# ---- Red Terminal additions ----
alias ls='ls --color=auto -F'
alias ll='ls -lah --color=auto'
alias grep='grep --color=auto'
alias ..='cd ..'
alias ...='cd ../..'
alias cls='clear'
alias py='python3'
alias v='vim'
pac()     { snakebar "$@"; }
install() { snakebar -S "$@"; }
upgrade() { snakebar -Syu; }
update()  { snakebar -Sy; }
remove()  { snakebar -Rns "$@"; }
search()  { pacman -Ss "$@"; }
paclean() { snakebar -Sc; }
[ -f /usr/bin/fastfetch ] && fastfetch
"""

SNAKEBAR = r"""#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# snakebar - красный прогресс-бар для pacman (стили: snake, blocks, dots).
# pacman работает в псевдотерминале; обёртка читает его прогресс и рисует свой бар.
import os, sys, pty, re, select, signal, shutil, termios, tty, time

RED = "\033[38;2;255;68;68m"
GOLD = "\033[38;2;255;198;109m"
GREEN = "\033[38;2;120;220;100m"
TXT = "\033[38;2;200;200;200m"
DIM = "\033[38;2;110;110;110m"
BOLD = "\033[1m"
RESET = "\033[0m"
STYLE = os.environ.get("SNAKE_STYLE", "snake")
START = time.time()

def make_bar(pct, name, speed):
    cols = shutil.get_terminal_size().columns
    w = max(18, cols - 46)
    filled = int(w * pct / 100)
    rest = w - filled
    if STYLE == "blocks":
        bar = RED + BOLD + "▰" * filled + DIM + "▱" * rest + RESET
    elif STYLE == "dots":
        bar = RED + BOLD + "●" * filled + DIM + "○" * rest + RESET
    else:
        body = RED + BOLD + "═" * filled + RESET
        if pct >= 100:
            head = GOLD + BOLD + "<:>" + RESET
        else:
            head = RED + BOLD + "~<:>~" + RESET
        bar = body + head + DIM + "·" * rest + RESET
    return "  " + bar + f" {GOLD}{pct}%{RESET} {TXT}{name}{RESET} {DIM}{speed}{RESET}"

def clear_line():
    sys.stdout.write("\r\033[K")

def parse_progress(text):
    m = re.search(r"\d+%", text)
    if not m:
        return None
    pct = int(m.group(0)[:-1])
    nm = re.search(r"([A-Za-z0-9_.+-]+)\s*\(\d+/\d+\)", text)
    name = nm.group(1) if nm else ""
    if not name:
        nm = re.search(r"\(\d+/\d+\)\s+([A-Za-z0-9_.+-]+)", text)
        name = nm.group(1) if nm else ""
    ms = re.search(r"([\d.]+\s+[KMG]?i?B/s)", text)
    speed = ms.group(1) if ms else ""
    return pct, name, speed

def drain(master):
    try:
        while True:
            r, _, _ = select.select([master], [], [], 0.05)
            if not r:
                break
            d = os.read(master, 65536)
            if not d:
                break
            yield d
    except OSError:
        return

def main():
    if len(sys.argv) < 2:
        print("usage: snakebar pacman [args...]", file=sys.stderr)
        sys.exit(2)
    cmd = sys.argv[1:]
    master, slave = pty.openpty()
    try:
        cols, rows = shutil.get_terminal_size((80, 24))
        import fcntl, struct
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
    except Exception:
        pass
    pid = os.fork()
    if pid == 0:
        os.setsid()
        try:
            import fcntl
            fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
        except Exception:
            pass
        os.dup2(slave, 0); os.dup2(slave, 1); os.dup2(slave, 2)
        if slave > 2:
            os.close(slave)
        os.close(master)
        os.execvp(cmd[0], cmd)
        os._exit(127)
    os.close(slave)

    old_termios = None
    if sys.stdin.isatty():
        old_termios = termios.tcgetattr(0)
        tty.setraw(0)

    def restore():
        if old_termios is not None:
            try:
                termios.tcsetattr(0, termios.TCSADRAIN, old_termios)
            except Exception:
                pass

    buf = b""
    status = None
    try:
        while True:
            rl, _, _ = select.select([0, master], [], [], 0.1)
            if 0 in rl:
                try:
                    data = os.read(0, 256)
                except OSError:
                    data = b""
                if data:
                    os.write(master, data)
            if master in rl:
                try:
                    data = os.read(master, 65536)
                except OSError:
                    data = b""
                if not data:
                    # EOF от pty: дочитали всё, ждём завершения ребёнка
                    done = os.waitpid(pid, os.WNOHANG)
                    if done[0] == pid:
                        status = done[1]
                        break
                    time.sleep(0.05)
                    continue
                buf += data
                while b"\n" in buf or b"\r" in buf:
                    idx_n = buf.find(b"\n")
                    idx_r = buf.find(b"\r")
                    if idx_n == -1 or (idx_r != -1 and idx_r < idx_n):
                        line, buf = buf[:idx_r], buf[idx_r + 1:]
                    else:
                        line, buf = buf[:idx_n], buf[idx_n + 1:]
                    text = line.decode("utf-8", "replace")
                    pr = parse_progress(text)
                    if pr is not None:
                        clear_line()
                        sys.stdout.write(make_bar(*pr))
                        sys.stdout.flush()
                    elif text.strip():
                        clear_line()
                        sys.stdout.write(text + "\n")
                        sys.stdout.flush()
            done = os.waitpid(pid, os.WNOHANG)
            if done[0] == pid:
                status = done[1]
                for d in drain(master):
                    buf += d
                for line in buf.decode("utf-8", "replace").splitlines():
                    if line.strip():
                        clear_line()
                        sys.stdout.write(line + "\n")
                buf = b""
                break
    finally:
        restore()
        secs = int(time.time() - START)
        clear_line()
        if status == 0:
            print(f"{GREEN}OK Готово{RESET} {DIM}· {secs} с{RESET}")
        elif status is not None:
            print(f"{RED}FAIL Ошибка{RESET} {DIM}· код {status >> 8} · {secs} с{RESET}")
    sys.exit((status >> 8) if status is not None else 1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"{RED}FAIL Прервано{RESET}")
        sys.exit(130)
"""

RANGER_RC = r"""# Red Terminal ranger
set preview_images true
set preview_images_method ueberzug
set draw_borders both
set column_ratios 1,2,5
set linemode sizemtime
set sort_case_insensitive true
set sort_natural true
set show_hidden false
set update_title true
set title_string Red Terminal ranger
set dirname_in_tabs true
set show_cursor true
set idle_delay 1800
set save_tabs_on_exit true

set preview_script ~/.config/ranger/scope.sh
set use_preview_script true

map zh set show_hidden!
map ee edit
map cg console mkdir%space
map dc console delete%space
"""

RIFLE = r"""# Red Terminal rifle
ext png|jpe?g|gif|bmp|webp|tiff, has feh, X, flag f = feh --scale-down "$@"
ext pdf, has zathura, X, flag f = zathura "$@"
ext mp4|mkv|avi|webm|mov, has mpv, X, flag f = mpv --loop=inf "$@"
ext ogg|mp3|wav|flac|m4a, has mpv, X, flag f = mpv --no-video "$@"
ext py, has vim, terminal = vim "$@"
ext sh, has vim, terminal = vim "$@"
mime ^text, has vim, terminal = vim "$@"
mime ^text, has less, terminal = less "$@"
ext html|htm, has firefox, X, flag f = firefox "$@"
ext tar|gz|xz|zip|7z|rar, has ranger, X, flag f = ranger "$@"
"""

SCOPE_SH = r"""#!/bin/sh
# scope.sh: превью картинок, pdf и видео в ranger
set -o noclobber -o noglob -o nounset -o pipefail
FILE="$1"
MIMETYPE=$(file --mime-type -Lb "$FILE" 2>/dev/null)
case "$MIMETYPE" in
    image/*) python3 -c 'from PIL import Image;import sys;im=Image.open(sys.argv[1]);im.thumbnail((512,512));im.save(sys.stdout.buffer,"PNG")' "$FILE" 2>/dev/null || exit 1 ;;
    application/pdf) pdftoppm -png -f 1 -l 1 -scale-to-x 512 -scale-to-y -1 "$FILE" /tmp/ranger_pdf && cat /tmp/ranger_pdf-1.png 2>/dev/null ;;
    video/*) ffmpegthumbnailer -i "$FILE" -o /dev/stdout -s 512 2>/dev/null ;;
    text/*) head -c 20000 "$FILE" ;;
esac
exit 0
"""

RANGER_INIT = "from . import archred\n"

ARCHRED = r"""# -*- coding: utf-8 -*-
# Схема archred для ranger — Red Terminal
from ranger.gui.colorscheme import Default
from ranger.gui.color import normal, bold

RED = (255, 68, 68)
GOLD = (255, 198, 109)
WHITE = (255, 255, 255)
GREY = (128, 128, 128)
CYAN = (78, 201, 209)
BLUE = (104, 164, 232)
DARKBG = (0, 0, 0)


class Scheme(Default):
    def use(self, context):
        fg, bg, attr = Default.use(self, context)
        if context.reset:
            return WHITE, DARKBG, normal
        bg = DARKBG
        if context.in_main_column:
            fg = RED if context.selected else WHITE
        else:
            fg = GREY
        if context.directory:
            fg, attr = RED, attr | bold
        elif context.executable:
            fg = GOLD
        elif context.media:
            fg = CYAN
        elif context.image:
            fg = BLUE
        elif context.archive:
            fg = GOLD
        if context.badinfo:
            attr = attr | bold
            fg = RED
        return fg, bg, attr
"""

def apply_pacman_conf():
    conf = "/etc/pacman.conf"
    backup = conf + ".bak"
    if not os.path.exists(backup):
        shutil.copy2(conf, backup)
    with open(conf, encoding="utf-8") as f:
        lines = f.readlines()
    out = []
    has_color = has_par = has_candy = False
    for line in lines:
        s = line.strip()
        if s == "ILoveCandy":
            has_candy = True
            out.append("#ILoveCandy  ; змея рисует свой бар\n")
            continue
        if s == "Color" or s == "#Color":
            has_color = True
            out.append("Color\n")
            continue
        if s.startswith("ParallelDownloads") or s.startswith("#ParallelDownloads"):
            has_par = True
            out.append("ParallelDownloads = 1\n")
            continue
        out.append(line)
    if not has_color:
        for i, l in enumerate(out):
            if l.strip().lower() == "[options]":
                out.insert(i + 1, "Color\n")
                break
    if not has_par:
        for i, l in enumerate(out):
            if l.strip().lower() == "[options]":
                out.insert(i + 2, "ParallelDownloads = 1\n")
                break
    with open(conf, "w", encoding="utf-8") as f:
        f.writelines(out)
    return has_candy

# ----------------------------------------------------------------------------
# ГЛАВНАЯ ЛОГИКА УСТАНОВКИ
# ----------------------------------------------------------------------------
def main():
    uid, gid, home = real_user()
    cfg = os.path.join(home, ".config")
    total = 9
    print(BANNER)
    print("\033[97mУстановщик Red Terminal: i3 · zsh · vim+jedi · ranger · змея\033[0m\n")
    if os.getuid() != 0:
        sys.exit("Запусти с sudo: sudo python3 arch_full_setup.py")

    step(1, total, "Пакеты Arch")
    install_packages()

    step(2, total, "i3: бар сверху, пилюли, зазоры 4px, красный акцент")
    i3conf = I3_CONFIG.replace("__WORKSPACES__", build_i3_config())
    write(os.path.join(cfg, "i3/config"), i3conf)
    write(os.path.join(cfg, "i3/wallpaper.sh"), WALLPAPER_SH, 0o755)

    step(3, total, "Статус-бар py_status.py с кликами")
    # если рядом с установщиком лежит твоя свежая версия py_status.py — берём её
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "py_status.py")
    if os.path.exists(local):
        shutil.copy2(local, os.path.join(cfg, "i3/py_status.py"))
    else:
        write(os.path.join(cfg, "i3/py_status.py"), PY_STATUS)
    write(os.path.join(home, ".xinitrc"), XINITRC, 0o744)

    step(4, total, "vim: автодополнение jedi, автоскобки, F5")
    write(os.path.join(home, ".vimrc"), VIMRC)

    step(5, total, "xfce4-terminal: чёрный фон, белый текст, красный курсор")
    write(os.path.join(cfg, "xfce4/terminal/terminalrc"), TERMINALRC)

    step(6, total, "zsh: powerline-промпт и алиасы")
    zshrc = os.path.join(home, ".zshrc")
    if os.path.exists(zshrc):
        shutil.copy2(zshrc, zshrc + ".bak")
    write(zshrc, ZSHRC)
    bashrc = os.path.join(home, ".bashrc")
    with open(bashrc, "a", encoding="utf-8") as f:
        f.write(BASHRC_APPEND)
    # zsh — оболочка по умолчанию
    if os.environ.get("SUDO_USER") and os.environ["SUDO_USER"] != "root":
        run(["chsh", "-s", shutil.which("zsh") or "/usr/bin/zsh", os.environ["SUDO_USER"]])
    else:
        run(["chsh", "-s", shutil.which("zsh") or "/usr/bin/zsh"])

    step(7, total, "snakebar: змея в баре загрузки pacman")
    write(os.path.join(home, ".local/bin/snakebar"), SNAKEBAR, 0o755)
    had_candy = apply_pacman_conf()

    step(8, total, "ranger: превью картинок и схема archred")
    # превью картинок: если ueberzug/ueberzugpp не установлены — честно переключаемся на w3m
    if not (shutil.which("ueberzugpp") or shutil.which("ueberzug")):
        RANGER_RC = RANGER_RC.replace("preview_images_method ueberzug",
                                      "preview_images_method w3m")
        cprint("[!]", "ueberzug не найден — превью картинок через w3m")
    write(os.path.join(cfg, "ranger/rc.conf"), RANGER_RC)
    write(os.path.join(cfg, "ranger/rifle.conf"), RIFLE)
    write(os.path.join(cfg, "ranger/colorschemes/__init__.py"), RANGER_INIT)
    write(os.path.join(cfg, "ranger/colorschemes/archred.py"), ARCHRED)
    write(os.path.join(cfg, "ranger/scope.sh"), SCOPE_SH, 0o755)

    step(9, total, "fastfetch, сервисы и права")
    write(os.path.join(cfg, "fastfetch/config.jsonc"), FASTFETCH)
    # права владельцу
    for p in [cfg, os.path.join(cfg, "i3"), os.path.join(cfg, "xfce4"), os.path.join(cfg, "ranger"),
              os.path.join(home, ".local")]:
        chown_path(p, uid, gid)
    for p in [os.path.join(cfg, "i3/config"), os.path.join(cfg, "i3/wallpaper.sh"),
              os.path.join(cfg, "i3/py_status.py"), os.path.join(home, ".vimrc"),
              os.path.join(cfg, "xfce4/terminal/terminalrc"), zshrc, bashrc,
              os.path.join(home, ".local/bin/snakebar"), os.path.join(cfg, "ranger/rc.conf"),
              os.path.join(cfg, "ranger/rifle.conf"),
              os.path.join(cfg, "ranger/colorschemes/archred.py"),
              os.path.join(cfg, "ranger/scope.sh"), os.path.join(cfg, "fastfetch/config.jsonc"),
              os.path.join(home, ".xinitrc")]:
        chown_path(p, uid, gid)
    # сервисы (если система с systemd, не в chroot)
    try:
        if os.path.exists("/run/systemd/system"):
            run(["systemctl", "enable", "--now", "NetworkManager"], quiet=True)
            run(["systemctl", "enable", "--now", "dunst"], quiet=True)
    except Exception:
        pass

    print("\n\033[38;2;255;68;68m══════════════ УСТАНОВКА ЗАВЕРШЕНА ══════════════\033[0m")
    print(f"""
{RED}Дальше:{RESET}
  1.  reboot
  2.  после входа:  startx        (или вход через ly)
  3.  в терминале:  exec zsh      (если не сменился сам)
  4.  проверь бар: значки звука и сети, клики работают
  5.  проверь змею: install fastfetch

{RED}Заметки:{RESET}
  - обои: положи картинку в {home}/wallpapers/python_neon_wall.png
  - звук/сеть, если значков нет: sudo systemctl enable --now NetworkManager
    и: systemctl --user enable --now pipewire pipewire-pulse wireplumber
  - стиль змеи: SNAKE_STYLE=blocks install vim
""")


if __name__ == "__main__":
    main()
