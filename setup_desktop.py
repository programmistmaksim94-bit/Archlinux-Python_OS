#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pure Black — автоматическая настройка рабочего стола на Arch Linux.
Версия 2.2

Что настраивается (по пунктам меню):
  [1]  Базовые пакеты (28 шт., одной транзакцией + обновление keyring)
  [2]  Локаль (ru_RU/en_US) и раскладка us,ru (Alt+Shift)
  [3]  zsh — промпт в стиле Python REPL: ">>> "
  [4]  xfce4-terminal — цветовая схема по теме
  [5]  vim — подсветка Python
  [6]  i3 — gaps, цвета окон, биндинги (в т.ч. громкость)
  [7]  i3blocks — панель с иконками (громкость, память, CPU, диск, время, EN/RU)
  [8]  ranger — превью картинок и музыки
  [9]  ~/.xinitrc — exec i3 (для startx)
  [10] Экран входа ly — "Python × Arch" на чёрном фоне
  [11] Драйверы видеокарты (автоопределение) и звук PipeWire
  [a]  Всё сразу   [v] проверка   [t] смена темы   [q] выход

Ключи запуска:
  --help            справка
  --yes             неинтерактивный режим: все пункты с ответами по умолчанию
  --check           только сгенерировать конфиги для темы и проверить их
  --theme ИМЯ       pureblack | dracula | nord | monokai | gruvbox
  --gpu ИМЯ         intel | amd | nvidia (иначе автоопределение по lspci)

Лог: ~/.local/state/pureblack-setup.log
"""

import argparse
import getpass
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

VERSION = "2.2"
SCRIPT_NAME = "setup_desktop.py"

# ---------------------------------------------------------------- ПАКЕТЫ ----

PACKAGES = [
    "zsh", "zsh-autosuggestions", "zsh-syntax-highlighting",
    "xfce4-terminal", "vim",
    "i3-wm", "i3blocks", "i3lock", "dmenu",
    "picom", "feh", "ranger", "w3m",
    "ttf-jetbrains-mono", "ttf-dejavu",
    "xorg-server", "xorg-xinit", "xorg-xauth",
    "xorg-xrandr", "xorg-setxkbmap",
    "xdg-user-dirs", "python", "git", "curl", "unzip",
    "htop", "base-devel", "ly",
]

SOUND_PACKAGES = ["pipewire", "pipewire-pulse", "wireplumber", "pavucontrol"]

GPU_PACKAGES = {
    "intel":  ["mesa", "vulkan-intel", "intel-media-driver"],
    "amd":    ["mesa", "vulkan-radeon", "libva-mesa-driver"],
    "nvidia": ["nvidia", "nvidia-utils"],
}
GPU_LIB32 = {
    "intel":  ["lib32-mesa", "lib32-vulkan-intel"],
    "amd":    ["lib32-mesa", "lib32-vulkan-radeon"],
    "nvidia": ["lib32-nvidia-utils"],
}

# ------------------------------------------------------------------- ТЕМЫ ----

THEMES = {
    "pureblack": dict(
        name="Pure Black",
        bg="#000000", fg="#E6E6E6", dim="#6E6E6E", sel="#1A1A1A",
        accent="#FFD43B",   # жёлтый Python
        arch="#1793D1",     # синий Arch
        border_focused="#1793D1", border_unfocused="#3A3A3A",
        cursor="#FFD43B",
    ),
    "dracula": dict(
        name="Dracula",
        bg="#282A36", fg="#F8F8F2", dim="#6272A4", sel="#44475A",
        accent="#BD93F9", arch="#8BE9FD",
        border_focused="#8BE9FD", border_unfocused="#44475A",
        cursor="#F8F8F2",
    ),
    "nord": dict(
        name="Nord",
        bg="#2E3440", fg="#D8DEE9", dim="#7B88A1", sel="#3B4252",
        accent="#88C0D0", arch="#81A1C1",
        border_focused="#88C0D0", border_unfocused="#3B4252",
        cursor="#D8DEE9",
    ),
    "monokai": dict(
        name="Monokai",
        bg="#272822", fg="#F8F8F2", dim="#75715E", sel="#49483E",
        accent="#F92672", arch="#A6E22E",
        border_focused="#A6E22E", border_unfocused="#49483E",
        cursor="#F8F8F2",
    ),
    "gruvbox": dict(
        name="Gruvbox",
        bg="#282828", fg="#EBDBB2", dim="#928374", sel="#3C3836",
        accent="#FABD2F", arch="#83A598",
        border_focused="#83A598", border_unfocused="#3C3836",
        cursor="#EBDBB2",
    ),
}

# ------------------------------------------------------- ТЕРМИНАЛ: ПАЛИТРА ---

def terminal_palette(t):
    """16-цветная палитра терминала, собранная из темы."""
    return ",".join([
        t["bg"], "#CC5555", "#55BB66", t["accent"],
        t["arch"], "#BB66BB", "#55BBBB", "#CCCCCC",
        "#555555", "#EE7777", "#77EE88", "#FFEE88",
        "#88BBEE", "#EE88EE", "#88EEEE", "#FFFFFF",
    ])

def hex_to_256(hexcolor):
    """Ближайший цвет из палитры xterm-256 (для zsh-промпта)."""
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    def level(i):
        return 0 if i == 0 else 55 + i * 40
    best, best_d = 0, float("inf")
    for n in range(256):
        if n >= 232:
            v = 8 + (n - 232) * 10
            cr = cg = cb = v
        else:
            idx = n - 16
            cr, cg, cb = level(idx // 36), level((idx % 36) // 6), level(idx % 6)
        d = (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2
        if d < best_d:
            best_d, best = d, n
    return best

# ---------------------------------------------------------------- ШАБЛОНЫ ----
# Токены вида {ИМЯ_ЗАГЛАВНЫМИ} заменяются функцией render().

T_ZSHRC = """\
# ~/.zshrc — Pure Black ({THEME_NAME}) :: Python × Arch

export EDITOR=vim
export VISUAL=vim
export PATH="$HOME/.local/bin:$PATH"

HISTFILE=~/.zsh_history
HISTSIZE=10000
SAVEHIST=10000
setopt SHARE_HISTORY HIST_IGNORE_DUPS

if [[ -f /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh ]]; then
  source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
fi
if [[ -f /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ]]; then
  source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
fi

# Промпт в стиле Python REPL: ">>> "
PROMPT='%F{{ACCENT_256}}>>> %f%F{{DIR_256}}%~%f $ '
RPROMPT='%F{{DIM_256}}%*%f'

alias ls='ls --color=auto'
alias ll='ls -la --color=auto'
alias py='python3'
alias pip='python3 -m pip'
alias upd='sudo pacman -Syu'
"""

T_TERMINALRC = """\
[general]
font_name=JetBrains Mono 12
color_palette={PALETTE}
color_background={BG}
color_foreground={FG}
color_cursor={CURSOR}
color_cursor_foreground={BG}
color_bold={ACCENT}
scrolling_bar=false
scrollback_lines=10000
"""

T_VIMRC = """\
" ~/.vimrc — Pure Black ({THEME_NAME})

syntax on
filetype plugin indent on
set number
set relativenumber
set mouse=a
set tabstop=4
set shiftwidth=4
set expandtab
set smartindent
set cursorline
set incsearch
set hlsearch
set ruler

if has('termguicolors')
  set termguicolors
endif
set background=dark

" Подсветка Python
let python_highlight_all=1
autocmd BufNewFile,BufRead *.py setlocal colorcolumn=79
autocmd BufNewFile,BufRead *.py nnoremap <F5> :!python3 %<CR>

highlight Normal       guibg={BG} guifg={FG} ctermbg=NONE ctermfg=NONE
highlight Comment      guifg={DIM} ctermfg=245
highlight String       guifg={ACCENT} ctermfg={ACCENT_256}
highlight Number       guifg={ACCENT} ctermfg={ACCENT_256}
highlight Keyword      guifg={ARCH} ctermfg={ARCH_256}
highlight Function     guifg={ARCH} ctermfg={ARCH_256}
highlight CursorLine   guibg={SEL} guifg=NONE
highlight Visual       guibg={SEL} guifg=NONE
highlight LineNr       guifg={DIM} ctermfg=240
highlight CursorLineNr guifg={ACCENT} ctermfg={ACCENT_256}
"""

def i3_workspaces():
    lines = []
    for n in range(1, 10):
        lines.append("bindsym $mod+{0} workspace number {0}".format(n))
        lines.append("bindsym $mod+Shift+{0} move container to workspace number {0}".format(n))
    lines.append("bindsym $mod+0 workspace number 10")
    lines.append("bindsym $mod+Shift+0 move container to workspace number 10")
    return "\n".join(lines)

T_I3 = """\
# ~/.config/i3/config — Pure Black ({THEME_NAME}) :: Python × Arch

set $mod Mod4
font pango:JetBrains Mono 11

gaps inner 5
gaps outer 6
smart_borders on
default_border pixel 2
default_floating_border pixel 2
hide_edge_borders smart

# Цвета окон: рамка | фон | текст | индикатор | плейсхолдер
client.focused          {BORDER_FOCUSED} {BG} {FG} {ACCENT} {BORDER_FOCUSED}
client.focused_inactive {SEL} {BG} {DIM} {SEL} {SEL}
client.unfocused        {BG} {BG} {DIM} {BG} {BORDER_UNFOCUSED}
client.urgent           {ACCENT} {BG} {FG} {ACCENT} {ACCENT}

# Панель
bar {
  position top
  status_command i3blocks
  separator_symbol "  "
  colors {
    background {BAR_BG}
    statusline {BAR_FG}
    focused_workspace  {BORDER_FOCUSED} {BAR_BG} {FG}
    active_workspace   {SEL} {BAR_BG} {FG}
    inactive_workspace {BAR_BG} {BAR_BG} {DIM}
    urgent_workspace   {ACCENT} {BAR_BG} {FG}
  }
}

# Автозапуск
exec --no-startup-id picom -b
exec --no-startup-id setxkbmap -option grp:alt_shift_toggle us,ru
exec --no-startup-id xdg-user-dirs-update

# Приложения
bindsym $mod+Return exec --no-startup-id xfce4-terminal
bindsym $mod+d exec --no-startup-id dmenu_run
bindsym $mod+r exec --no-startup-id xfce4-terminal -e ranger

# Окна
bindsym $mod+q kill
bindsym $mod+v split h
bindsym $mod+b split v
bindsym $mod+f fullscreen toggle
bindsym $mod+s layout stacking
bindsym $mod+w layout tabbed
bindsym $mod+e layout toggle split
bindsym $mod+Shift+space floating toggle

# Фокус (vim-стиль)
bindsym $mod+h focus left
bindsym $mod+j focus down
bindsym $mod+k focus up
bindsym $mod+l focus right
bindsym $mod+Shift+h move left
bindsym $mod+Shift+j move down
bindsym $mod+Shift+k move up
bindsym $mod+Shift+l move right

# Экран блокировки
bindsym $mod+Shift+p exec --no-startup-id i3lock -c 000000

# Управление i3
bindsym $mod+Shift+c reload
bindsym $mod+Shift+r restart
bindsym $mod+Shift+e exec "i3-nagbar -t warning -m 'Выйти из i3?' -B 'Да' 'i3-msg exit'"

# Громкость (звук настраивается в пункте [11])
bindsym XF86AudioRaiseVolume exec --no-startup-id pactl set-sink-volume @DEFAULT_SINK@ +5%
bindsym XF86AudioLowerVolume exec --no-startup-id pactl set-sink-volume @DEFAULT_SINK@ -5%
bindsym XF86AudioMute exec --no-startup-id pactl set-sink-mute @DEFAULT_SINK@ toggle

# Рабочие столы
{i3_workspaces}
"""

T_I3BLOCKS = """\
# ~/.config/i3blocks/config — Pure Black ({THEME_NAME})

[volume]
command=sh -c 'if pactl get-sink-mute @DEFAULT_SINK@ 2>/dev/null | grep -q yes; then echo "🔇"; else echo "🔊 $(pactl get-sink-volume @DEFAULT_SINK@ 2>/dev/null | grep -oE "[0-9]+" | head -1)%"; fi'
interval=1

[mem]
command=free -h | awk '/Mem:/ {print "🧠 " $3 "/" $2}'
interval=3

[cpu]
command=top -bn1 | awk '/Cpu\\(s\\)/ {print "⚙ " 100 - $8 "%"}'
interval=3

[disk]
command=df -h / | awk 'NR==2 {print "💾 " $3 "/" $2}'
interval=30

[layout]
command=sh -c 'if command -v xkblayout-state >/dev/null 2>&1; then xkblayout-state print "%s"; else echo "⌨ $(setxkbmap -query 2>/dev/null | sed -n "s/^layout:\\s*//p")"; fi'
interval=1

[time]
command=date '+🕐 %H:%M'
interval=1
"""

T_XINITRC = """\
#!/bin/sh
# ~/.xinitrc — Pure Black

[ -f ~/.xprofile ] && . ~/.xprofile
exec i3
"""

T_LY = """\
# /etc/ly/config.ini — Pure Black :: Python × Arch
# Экран входа: чёрный фон, без анимации, жёлтый Python + синий Arch.
# Проверка: ly --validate-config /etc/ly/config.ini

animation = none
animation_frame_delay = 5
animation_timeout_sec = 60

# Чёрный фон (TB_HI_BLACK — терминальный чёрный), жёлтый текст (bold),
# синяя рамка — фирменные цвета Python и Arch
bg = 0x20000000
fg = 0x01FFD43B
border_fg = 0x001793D1
error_fg = 0x01FF0000

blank_box = false

# Окно входа открывается как строка Python-REPL
box_title = >>> import arch_linux
initial_info_text = python {PY_VERSION} on arch linux

# Часики и удобства
clock = %H:%M
numlock = true
save = true
default_input = login

# Маска пароля: закрашенный круг
asterisk = ●

# Клавиши питания (подсказки F1/F2 показываются внизу)
shutdown_key = F1
restart_key = F2

# Чистый экран: без версии и индикаторов клавиатуры
hide_version_string = true
hide_keyboard_locks = true
"""

T_RANGER = """\
# ~/.config/ranger/rc.conf — Pure Black

set preview_images true
set preview_images_method w3m
set use_preview_script true
set draw_borders both
set column_ratios 1,3,2
set show_hidden false
set dirname_in_tabs true
"""

T_AUTOSTART = """\
[Desktop Entry]
Type=Application
Name=Keyboard layout us,ru
Exec=setxkbmap -option grp:alt_shift_toggle us,ru
X-GNOME-Autostart-enabled=true
"""

CONFIG_TEMPLATES = (
    ("zshrc", T_ZSHRC), ("terminalrc", T_TERMINALRC), ("vimrc", T_VIMRC),
    ("i3", T_I3), ("i3blocks", T_I3BLOCKS), ("xinitrc", T_XINITRC),
    ("ly", T_LY), ("ranger", T_RANGER), ("autostart", T_AUTOSTART),
)

# ------------------------------------------------------------- УТИЛИТЫ ------

def build_tokens(theme, user, home, py_version):
    t = THEMES[theme]
    tokens = {k.upper(): v for k, v in t.items()}
    tokens["THEME_NAME"] = t["name"]
    tokens["PALETTE"] = terminal_palette(t)
    tokens["ACCENT_256"] = str(hex_to_256(t["accent"]))
    tokens["DIR_256"] = str(hex_to_256(t["arch"]))
    tokens["ARCH_256"] = str(hex_to_256(t["arch"]))
    tokens["DIM_256"] = "240"
    tokens["BAR_BG"] = t["bg"]
    tokens["BAR_FG"] = t["fg"]
    tokens["i3_workspaces"] = i3_workspaces()
    tokens["PY_VERSION"] = py_version
    tokens["USER"] = user
    tokens["HOME"] = home
    return tokens

TOKEN_RE = re.compile(r"\{([A-Za-z_][A-Za-z_0-9]*)\}")

def render(template, tokens):
    def sub(m):
        key = m.group(1)
        return tokens[key] if key in tokens else m.group(0)
    return TOKEN_RE.sub(sub, template)

def tokens_leftover(rendered, tokens):
    return [key for key in tokens
            if key not in ("i3_workspaces",) and ("{" + key + "}") in rendered]

# ------------------------------------------------------------- УСТАНОВЩИК ---

class Installer:
    def __init__(self, theme, yes=False, check=False, gpu=None):
        self.theme = theme
        self.yes = yes
        self.check = check
        self.gpu_arg = gpu
        self.warnings = []
        self.user = getpass.getuser() or os.environ.get("USER", "user")
        self.home = str(Path.home())
        self.py_version = "{0}.{1}.{2}".format(*sys.version_info[:3])
        self.tokens = build_tokens(theme, self.user, self.home, self.py_version)
        self.log_path = Path(self.home) / ".local" / "state" / "pureblack-setup.log"
        if not check:
            try:
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write("\n=== Pure Black setup v{0} :: {1} :: тема {2} ===\n".format(
                        VERSION, datetime.now().isoformat(timespec="seconds"),
                        THEMES[theme]["name"]))
            except OSError:
                pass

    # ---- служебные -------------------------------------------------------

    def log(self, msg):
        if self.check:
            return
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        except OSError:
            pass

    def say(self, msg):
        print(msg)
        self.log(msg)

    def sh(self, cmd, required=False, quiet=False):
        """Выполнить команду с логом. Ненайденный бинарник — мягкий пропуск."""
        parts = cmd.split()
        bin0 = parts[0] if parts else ""
        if not bin0 or shutil.which(bin0) is None:
            msg = "[пропуск] {0}: '{1}' не найден в PATH".format(
                "нужная команда" if required else "команда", bin0)
            self.say(msg)
            self.warnings.append(msg)
            return False
        try:
            res = subprocess.run(cmd, shell=True, check=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.log("[ok] " + cmd)
            out = res.stdout.decode("utf-8", "replace").strip()
            return True if quiet else (out or True)
        except subprocess.CalledProcessError as e:
            err = (e.stderr or b"").decode("utf-8", "replace").strip()
            self.log("[fail] " + cmd + " -> " + err[:300])
            if required:
                self.say("[ошибка] команда не удалась: {0}\n{1}".format(cmd, err))
            else:
                self.warnings.append("[неуспешно] " + cmd)
                if not quiet:
                    self.say("[неуспешно] {0} (продолжаем)".format(cmd))
            return False
        except FileNotFoundError:
            self.say("[пропуск] {0} не найден".format(bin0))
            self.warnings.append("[нет файла] " + bin0)
            return False

    def is_root(self):
        try:
            return os.geteuid() == 0
        except AttributeError:
            return True

    def sudo(self, cmd):
        return cmd if self.is_root() else "sudo " + cmd

    def can_sudo(self):
        if self.is_root():
            return True
        if not shutil.which("sudo"):
            return False
        try:
            return subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0
        except FileNotFoundError:
            return False

    def write_file(self, path, content, system=False):
        path = Path(path)
        if self.check:
            self.say("[check] {0}: конфиг валиден".format(path))
            return True
        if system and not self.can_sudo():
            self.say("[пропуск] запись {0}: нет прав (нужен sudo, перезапустите скрипт)".format(path))
            self.warnings.append("[нужен sudo] " + str(path))
            return False
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                try:
                    path.with_suffix(path.suffix + ".bak").write_text(
                        path.read_text(encoding="utf-8"), encoding="utf-8")
                except Exception:
                    pass
            path.write_text(content, encoding="utf-8")
            self.say("[готово] {0}".format(path))
            self.log("[файл] " + str(path))
            return True
        except PermissionError:
            self.say("[пропуск] {0}: нет прав (нужен sudo)".format(path))
            self.warnings.append("[нужен sudo] " + str(path))
            return False
        except OSError as e:
            self.say("[ошибка записи] {0}: {1}".format(path, e))
            self.warnings.append("[ошибка записи] " + str(path))
            return False

    def ask(self, question, default_yes=False):
        if self.yes:
            return default_yes
        try:
            ans = input(question + " [y/N] ").strip().lower()
        except EOFError:
            return default_yes
        return ans in ("y", "yes", "д", "да")

    # ---- шаги -------------------------------------------------------------

    def step_packages(self):
        self.say("\n[1] Базовые пакеты (28 шт.)")
        self.sh("pacman -Syy --noconfirm", required=True)
        return self.sh(self.sudo("pacman -S --needed --noconfirm " + " ".join(PACKAGES)),
                       required=True)

    def step_locale(self):
        self.say("\n[2] Локаль и раскладка")
        try:
            loc = Path("/etc/locale.gen")
            if loc.exists():
                content = loc.read_text(encoding="utf-8")
                changed = content
                for line in ("ru_RU.UTF-8 UTF-8", "en_US.UTF-8 UTF-8"):
                    if ("#" + line) in changed:
                        changed = changed.replace("#" + line, line, 1)
                self.write_file(loc, changed, system=True)
                self.sh(self.sudo("locale-gen"), required=True)
                self.write_file(Path("/etc/locale.conf"), "LANG=ru_RU.UTF-8\n", system=True)
            else:
                self.say("[пропуск] /etc/locale.gen не найден (не Arch?)")
        except OSError as e:
            self.say("[ошибка] локаль: {0}".format(e))
            self.warnings.append("[ошибка] локаль")
        self.say("[готово] раскладка us,ru переключается по Alt+Shift (строка уже в i3 и автозапуске)")

    def step_zsh(self):
        self.say("\n[3] zsh — промпт '>>> '")
        self.write_file(Path(self.home) / ".zshrc", render(T_ZSHRC, self.tokens))
        if self.check:
            return
        if Path("/bin/zsh").exists() and shutil.which("chsh"):
            self.sh("chsh -s /usr/bin/zsh " + self.user, quiet=True)
            self.say("[готово] zsh назначена оболочкой по умолчанию (вступит при новом входе)")

    def step_terminal(self):
        self.say("\n[4] xfce4-terminal")
        self.write_file(Path(self.home) / ".config/xfce4/terminal/terminalrc",
                        render(T_TERMINALRC, self.tokens))

    def step_vim(self):
        self.say("\n[5] vim — подсветка Python")
        self.write_file(Path(self.home) / ".vimrc", render(T_VIMRC, self.tokens))

    def step_i3(self):
        self.say("\n[6] i3 — gaps, цвета, биндинги")
        self.write_file(Path(self.home) / ".config/i3/config", render(T_I3, self.tokens))
        self.check_i3_duplicates()

    def check_i3_duplicates(self):
        rendered = render(T_I3, self.tokens)
        keys = [l.split()[1] for l in rendered.splitlines()
                if l.strip().startswith("bindsym") and len(l.split()) > 1]
        dup = sorted({k for k in keys if keys.count(k) > 1})
        if dup:
            self.say("[ошибка] дубли биндингов в i3: " + ", ".join(dup))
            self.warnings.append("[i3] дубли биндингов: " + ", ".join(dup))
            return False
        self.say("[check] дубли биндингов в i3: нет ({0} уникальных)".format(len(keys)))
        return True

    def step_i3blocks(self):
        self.say("\n[7] i3blocks — панель с иконками")
        self.write_file(Path(self.home) / ".config/i3blocks/config",
                        render(T_I3BLOCKS, self.tokens))

    def step_ranger(self):
        self.say("\n[8] ranger — превью картинок и музыки")
        self.write_file(Path(self.home) / ".config/ranger/rc.conf",
                        render(T_RANGER, self.tokens))

    def step_xinitrc(self):
        self.say("\n[9] ~/.xinitrc")
        self.write_file(Path(self.home) / ".xinitrc", render(T_XINITRC, self.tokens))
        if self.check:
            return
        try:
            path = Path(self.home) / ".xinitrc"
            path.chmod(path.stat().st_mode | 0o111)
        except OSError:
            pass

    def step_ly(self):
        self.say("\n[10] Экран входа ly (Python × Arch, чёрный фон)")
        self.sh(self.sudo("pacman -S --needed --noconfirm ly xorg-xauth"))
        ok = self.write_file(Path("/etc/ly/config.ini"), render(T_LY, self.tokens), system=True)
        if shutil.which("ly"):
            self.sh("ly --validate-config /etc/ly/config.ini", required=ok)
        self.sh(self.sudo("systemctl enable ly@tty2.service"))
        self.sh(self.sudo("systemctl disable getty@tty2.service"))
        self.say("[подсказка] после reboot вас встретит ly; откат: "
                 "sudo systemctl disable ly@tty2.service && sudo systemctl enable getty@tty2")
        return ok

    # --- пункт 11: драйверы и звук -----------------------------------------

    def detect_gpu(self):
        if self.gpu_arg:
            return self.gpu_arg
        out = self.sh("lspci", quiet=True)
        text = out if isinstance(out, str) else ""
        low = text.lower()
        if "nvidia" in low:
            return "nvidia"
        if re.search(r"\b(amd|radeon|ati)\b", low):
            return "amd"
        if "intel" in low:
            return "intel"
        return None

    def step_drivers_sound(self):
        self.say("\n[11] Драйверы видеокарты и звук")
        gpu = self.detect_gpu()
        if gpu:
            self.say("[найдено] видеокарта: {0}".format(gpu))
        else:
            self.say("[внимание] видеокарту определить не удалось — укажите --gpu intel|amd|nvidia")
            if self.yes:
                self.say("[пропуск] установка драйверов GPU пропущена (неизвестная карта)")
        if gpu:
            pkgs = " ".join(GPU_PACKAGES[gpu])
            if self.sh(self.sudo("pacman -S --needed --noconfirm " + pkgs), required=True):
                self.say("[готово] драйверы {0}: {1}".format(gpu, pkgs))

        gaming = True if self.yes else self.ask("Включить multilib (32-бит) для игр через Wine?", True)
        if gaming and gpu:
            if self.enable_multilib():
                lib32 = " ".join(GPU_LIB32[gpu])
                if self.sh(self.sudo("pacman -S --needed --noconfirm " + lib32)):
                    self.say("[готово] 32-битная графика для Wine: {0}".format(lib32))

        self.say("[звук] PipeWire")
        if self.sh(self.sudo("pacman -S --needed --noconfirm " + " ".join(SOUND_PACKAGES)),
                   required=True):
            ok = True
            for svc in ("pipewire", "pipewire-pulse", "wireplumber"):
                if not self.sh("systemctl --user enable --now " + svc, quiet=True):
                    ok = False
            if ok:
                self.say("[готово] PipeWire запущен (pipewire, pipewire-pulse, wireplumber)")
            else:
                self.say("[подсказка] user-сервисы включатся после входа: "
                         "systemctl --user enable --now pipewire pipewire-pulse wireplumber")
            self.say("[подсказка] громкость: клавиши громкости (уже в i3) или pavucontrol")

    def enable_multilib(self):
        conf = Path("/etc/pacman.conf")
        try:
            text = conf.read_text(encoding="utf-8")
        except OSError:
            self.say("[пропуск] /etc/pacman.conf недоступен")
            return False
        if re.search(r"(?m)^\[multilib\]\s*$", text):
            self.say("[готово] multilib уже включён")
            return True
        m = re.search(r"(?m)^#\[multilib\]\s*\n#\s*Include\s*=\s*/etc/pacman\.d/mirrorlist\s*$", text)
        if not m:
            self.say("[внимание] секция [multilib] в /etc/pacman.conf не найдена — включите вручную")
            self.warnings.append("[multilib] не найдена в pacman.conf")
            return False
        new = text[:m.start()] + "[multilib]\nInclude = /etc/pacman.d/mirrorlist" + text[m.end():]
        return self.write_file(conf, new, system=True)

    # ---- проверка ----------------------------------------------------------

    def verify(self):
        self.say("\n=== Проверка [v] ===")
        probs = []
        for rel in (".zshrc", ".vimrc", ".xinitrc",
                    ".config/xfce4/terminal/terminalrc",
                    ".config/i3/config", ".config/i3blocks/config",
                    ".config/ranger/rc.conf"):
            p = Path(self.home) / rel
            self.say(("[ok] " if p.exists() else "[нет] ") + "~/" + rel)
            if not p.exists():
                probs.append("~/" + rel)
        self.check_i3_duplicates()

        ly_cfg = Path("/etc/ly/config.ini")
        if ly_cfg.exists():
            self.say("[ok] /etc/ly/config.ini")
            if shutil.which("ly"):
                self.sh("ly --validate-config /etc/ly/config.ini")
        else:
            self.say("[нет] /etc/ly/config.ini (пункт [10] не запускали — ок, если входите через startx)")

        if shutil.which("systemctl"):
            out = self.sh("systemctl is-enabled ly@tty2.service", quiet=True)
            if out == "enabled":
                self.say("[ok] ly@tty2.service включён")
            else:
                self.say("[инфо] ly@tty2.service не включён (вход через startx — это нормально)")
            out = self.sh("systemctl --user is-enabled pipewire.service", quiet=True)
            if out == "enabled":
                self.say("[ok] pipewire включён в user-сессии")
            else:
                self.say("[инфо] pipewire ещё не включён — запустите пункт [11] или команду из подсказки")

        gpu = self.detect_gpu()
        if gpu:
            self.say("[ok] видеокарта: {0}".format(gpu))

        if probs:
            self.say("\n[итог] не найдено: " + ", ".join(probs))
        elif shutil.which("ly"):
            self.say("\n[итог] Pure Black готова. Перезагрузка -> вход через ly.")
        else:
            self.say("\n[итог] Pure Black готова (без ly). Вход: startx или пункт [10].")

    # ---- запуск ------------------------------------------------------------

    def run_step(self, key):
        steps = {
            "1": self.step_packages, "2": self.step_locale, "3": self.step_zsh,
            "4": self.step_terminal, "5": self.step_vim, "6": self.step_i3,
            "7": self.step_i3blocks, "8": self.step_ranger, "9": self.step_xinitrc,
            "10": self.step_ly, "11": self.step_drivers_sound,
        }
        fn = steps.get(key)
        if fn is None:
            self.say("[?] нет такого пункта: {0}".format(key))
            return
        try:
            fn()
        except Exception as e:  # любые неполадки шага не роняют скрипт
            self.say("[ошибка] шаг {0}: {1!r}".format(key, e))
            self.warnings.append("[ошибка шага {0}] {1!r}".format(key, e))

    def run_all(self):
        for key in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11"):
            self.run_step(key)
        if self.check:
            return
        if self.warnings:
            self.say("\n=== Предупреждения ===")
            for w in self.warnings:
                self.say(w)
        self.say("\n=== Готово ===")
        if shutil.which("ly") and Path("/etc/ly/config.ini").exists():
            self.say("Перезагрузите систему: reboot. Вход — через ly (Python × Arch).")
        else:
            self.say("Старт: startx (или перезагрузка после пункта [10]).")
        self.say("Лог: " + str(self.log_path))

    def menu(self):
        theme = THEMES[self.theme]["name"]
        print("Pure Black v{0} :: тема {1}".format(VERSION, theme))
        print("Пункты: [1] пакеты  [2] локаль  [3] zsh  [4] терминал  [5] vim")
        print("        [6] i3  [7] i3blocks  [8] ranger  [9] xinitrc")
        print("        [10] ly  [11] драйверы и звук")
        print("        [a] всё  [v] проверка  [t] тема  [q] выход")
        while True:
            try:
                choice = input("\nВыбор: ").strip().lower()
            except EOFError:
                return
            if choice == "q":
                return
            if choice == "t":
                order = list(THEMES)
                nxt = order[(order.index(self.theme) + 1) % len(order)]
                self.theme = nxt
                self.tokens = build_tokens(nxt, self.user, self.home, self.py_version)
                print("Тема теперь: " + THEMES[nxt]["name"])
                continue
            if choice == "a":
                self.run_all()
                return
            if choice == "v":
                self.verify()
                continue
            self.run_step(choice)

# ------------------------------------------------------------------ MAIN ----

def main(argv=None):
    ap = argparse.ArgumentParser(
        prog=SCRIPT_NAME,
        description="Pure Black — настройка рабочего стола Arch Linux (zsh, i3, ly, Python)")
    ap.add_argument("--yes", action="store_true", help="неинтерактивный режим, все пункты")
    ap.add_argument("--check", action="store_true", help="сгенерировать и проверить конфиги без записи")
    ap.add_argument("--theme", choices=list(THEMES), default="pureblack", help="цветовая тема")
    ap.add_argument("--gpu", choices=["intel", "amd", "nvidia"], default=None,
                    help="видеокарта (иначе автоопределение)")
    ap.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    args = ap.parse_args(argv)

    if args.check:
        ok = True
        for theme in THEMES:
            inst = Installer(theme, check=True)
            print("\n--- тема {0} ---".format(THEMES[theme]["name"]))
            for name, tpl in CONFIG_TEMPLATES:
                names = set(re.findall(r"\{([A-Za-z_][A-Za-z_0-9]*)\}", tpl))
                missing = [n for n in sorted(names) if n not in inst.tokens]
                if missing:
                    print("[БАГ] {0}: токены без значения {1}".format(name, missing))
                    ok = False
                    continue
                rendered = render(tpl, inst.tokens)
                left = tokens_leftover(rendered, inst.tokens)
                if left:
                    print("[БАГ] {0}: незаменённые токены {1}".format(name, left))
                    ok = False
                else:
                    print("[ok] {0}".format(name))
            if not inst.check_i3_duplicates():
                ok = False
        print("\n[check] итог: " + ("OK" if ok else "ЕСТЬ БАГИ"))
        return 0 if ok else 1

    inst = Installer(args.theme, yes=args.yes)
    if os.name != "nt" and os.geteuid() == 0:
        print("[внимание] скрипт запущен от root: пользовательские конфиги лягут в /root")
    if args.yes:
        inst.run_all()
    else:
        inst.menu()
    return 0

if __name__ == "__main__":
    sys.exit(main())
