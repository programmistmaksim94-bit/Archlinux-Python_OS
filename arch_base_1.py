#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================
# 01_arch_base.py — ETAP 1/3: bazovaya sistema Arch Linux
# Stil: BlackArch Brutal | dlya ISO Arch Linux, zapusk ot root
# =============================================================
import os, sys, subprocess, time, getpass, shutil, re, random

W = 78

class C:
    R  = '\033[1;31m'   # krasnyy
    G  = '\033[1;32m'   # zelenyy
    Y  = '\033[1;33m'   # zheltyy
    CY = '\033[1;36m'   # goluboy
    BL = '\033[1;34m'   # siniy
    WH = '\033[1;37m'   # belyy
    D  = '\033[2m'      # tusklyy
    N  = '\033[0m'

# ---------- LOGOTIP ----------
def _seg(parts):
    # parts: [(color, text), ...] -> gotovaya stroka s ANSI
    return ''.join(c + t + C.N for c, t in parts)

_R, _Y, _BL, _WH = C.R, C.Y, C.BL, C.WH

ARCH_ROWS = [
    '               ##',
    '              ####',
    '              ####',
    '            ######',
    '           ########',
    '          ####  ####',
    '         ####    ####',
    '       ######    ######',
    '      ######      ######',
]
T_ROWS_P = [' ____  ', '|  _ \\ ', '| |_) |', '|  __/ ', '|_|    ']
T_ROWS_Y = [' _   _ ', '| | | |', '| |_| |', '|  _  |', '|_| |_|']
T_ROWS_T = [' _____ ', '|_   _|', '  | |  ', '  | |  ', '  |_|  ']
T_ROWS_H = T_ROWS_Y
T_ROWS_O = ['  ___  ', ' / _ \\ ', '| | | |', '| |_| |', ' \\___/ ']
T_ROWS_N = [' _   _ ', '| \\ | |', '|  \\| |', '| |\\  |', '|_| \\_|']
T_ROWS_I = [' _ ', '(_)', '| |', '| |', '|_|']
T_ROWS_3 = [' _____ ', '|__  / ', '  / /  ', ' / /_  ', '/____| ']

def banner():
    rows = []
    for r in ARCH_ROWS:
        rows.append([(C.R, r)])
    rows.append([])
    rows.append([(_Y, '             |'), (_BL, 'oo'), (_Y, '|')])
    rows.append([(_Y, '              ===')])
    rows.append([(_R, '              \\/')])
    rows.append([])
    title = []
    for i in range(5):
        title.append(T_ROWS_P[i] + T_ROWS_Y[i] + T_ROWS_T[i] + T_ROWS_H[i]
                     + T_ROWS_O[i] + T_ROWS_N[i] + '  ' + T_ROWS_I[i] + ' ' + T_ROWS_3[i])
    for r in title:
        rows.append([(_WH, r)])
    sub = '  ----  ARCH LINUX  .  I3  .  ETAP 1/3: BAZOVAYA SISTEMA  ----  '
    rows.append([(C.R, sub)])
    print()
    for parts in rows:
        txt = ''.join(t for _, t in parts)
        pad = max(0, (W - len(txt)) // 2)
        print(' ' * pad + _seg(parts))
    print()

# ---------- UI ----------
def hr(ch='─', color=None):
    print((color or C.R) + ch * W + C.N)

def step(n, total, title):
    line = ' ETAP %d/%d: %s ' % (n, total, title.upper())
    pad = (W - len(line) - 2) // 2
    print()
    print(C.R + '╔' + '═' * (pad + 1) + C.WH + C.B + line + C.N + C.R + '═' * (W - pad - len(line) - 3) + '╗' + C.N)

def ok(m):    print('  ' + C.G + '[OK]' + C.N + ' ' + m)
def warn(m):  print('  ' + C.Y + '[!!]' + C.N + ' ' + m)
def err(m):   print('  ' + C.R + '[XX]' + C.N + ' ' + m)
def info(m):  print('  ' + C.CY + '[..]' + C.N + ' ' + C.D + m + C.N)
def sub(m):   print('  ' + C.WH + '▸' + C.N + ' ' + m)
def ask(m, default=''):
    s = input('  ' + C.R + '▸ ' + C.N + m + (C.D + ' [' + default + ']' + C.N if default else '') + ': ').strip()
    return s or default
def ask_pass(m):
    while True:
        p1 = getpass.getpass('  ' + C.R + '▸ ' + C.N + m + ': ')
        p2 = getpass.getpass('  ' + C.R + '▸ ' + C.N + m + ' (eshche raz): ')
        if p1 and p1 == p2:
            return p1
        err('Paroli ne sovpadayut ili pusty — povtorite')

FRAMES = '|/-\\'
def spinner_run(args, text, log_file=None):
    f = open(log_file, 'w') if log_file else None
    p = subprocess.Popen(args, stdout=f if f else subprocess.PIPE,
                         stderr=subprocess.STDOUT if f else None)
    i = 0
    while p.poll() is None:
        print('\r  ' + C.CY + FRAMES[i % 4] + C.N + ' ' + text + '   ', end='', flush=True)
        i += 1; time.sleep(0.15)
    print('\r' + ' ' * (len(text) + 8) + '\r', end='')
    if f: f.close()
    return p.returncode

def sh(args, chroot=False, quiet=False):
    if chroot:
        args = ['arch-chroot', '/mnt'] + args
    return subprocess.call(args)

# ---------- SHAGI ----------
TOTAL = 9

def step1_env():
    step(1, TOTAL, 'Proverka okruzheniya')
    if os.geteuid() != 0:
        err('Zapustite ot root: python3 01_arch_base.py'); sys.exit(1)
    ok('Prava root polucheny')
    if not os.path.exists('/etc/arch-release'):
        warn('Eto ne Arch ISO — prodolzhaem na vash risk')
    else:
        ok('Arch Linux podtverzhden')
    sh(['timedatectl', 'set-ntp', 'true'])
    ok('NTP aktivirovan (vremya sinhriniziruetsya)')

def step2_network():
    step(2, TOTAL, 'Set i iwctl')
    if subprocess.call(['ping', '-c1', '-W3', 'archlinux.org'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
        ok('Internet est, iwctl ne nuzhen')
        return
    warn('Set ne podklyuchena — podklyuchite Wi-Fi cherez iwctl:')
    print(C.CY)
    print('     iwctl                                   # zapusk')
    print('     station wlan0 scan                      # poisk setey')
    print('     station wlan0 get-networks              # spisok')
    print('     station wlan0 connect IMYA_SETI         # parol poprosit')
    print('     exit                                    # vyhod iz iwctl' + C.N)
    while subprocess.call(['ping', '-c1', '-W3', 'archlinux.org'],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
        time.sleep(3)
    ok('Set podklyuchena, prodolzhaem')

def list_disks():
    out = subprocess.check_output(['lsblk', '-d', '-n', '-o', 'NAME,SIZE,MODEL']).decode()
    return [l.strip() for l in out.splitlines() if l.strip()]

def step3_disk():
    step(3, TOTAL, 'Razmetka diska')
    for d in list_disks(): print('     ' + C.D + d + C.N)
    dev = ask('Ukazhite disk (naprimer /dev/sda)', '')
    if not dev.startswith('/dev/'):
        err('Nepravilnyy put'); sys.exit(1)
    base = os.path.basename(dev)
    is_nvme = base.startswith('nvme')
    part1 = '/dev/' + (base + 'p1' if is_nvme else base + '1')
    part2 = '/dev/' + (base + 'p2' if is_nvme else base + '2')
    print()
    warn('VSE dannye na %s budut unichtozheny!' % dev)
    if ask('Razmetit %s (sfdisk)? [y/N]' % dev).lower() != 'y':
        sub('Rezhim "disk uzhe razmechen"')
        while True:
            e = ask('Put k EFI-razdelu (fat32)')
            r = ask('Put k kornevomu razdelu (ext4)')
            if e and r: break
            err('Ukazhite oba razdela')
    else:
        if ask('Podtverdite eshche raz: steret %s? [y/N]' % dev).lower() != 'y':
            err('Otneneno'); sys.exit(1)
        sfdisk = 'label: gpt\nname=ESP,size=1GiB,type=uefi\nname=ROOT,type=linux\n'
        if sh(['sfdisk', dev], quiet=True) != 0:
            subprocess.run(['sfdisk', dev], input=sfdisk.encode())
        if sh(['mkfs.fat', '-F32', part1]) != 0 or sh(['mkfs.ext4', '-F', part2]) != 0:
            err('Oshibka formatirovaniya'); sys.exit(1)
        ok('Razdely sozdany: EFI (1 GiB) + ROOT (ext4)')
    if sh(['mount', part2, '/mnt']) != 0:
        err('Ne udalos smontirovat root'); sys.exit(1)
    os.makedirs('/mnt/boot', exist_ok=True)
    sh(['mount', part1, '/mnt/boot'])
    ok('Razdely smontirovany: /mnt i /mnt/boot')
    return part2

def step4_pacstrap():
    step(4, TOTAL, 'Ustanovka bazy')
    sh(['pacman', '-Sy'], quiet=True)
    pkgs = ['base', 'linux', 'linux-firmware', 'intel-ucode', 'base-devel', 'sudo',
            'nano', 'vim', 'git', 'python', 'terminus-font',
            'mesa', 'vulkan-intel', 'intel-media-driver', 'xf86-video-intel',
            'sof-firmware', 'alsa-ucm-conf', 'pipewire', 'pipewire-pulse',
            'wireplumber', 'pipewire-alsa', 'iwd']
    rc = spinner_run(['pacstrap', '-K', '/mnt'] + pkgs,
                     'pacstrap: baza + drayvery (eto dolgo)', '/tmp/pacstrap.log')
    if rc != 0:
        err('pacstrap zavershilsya s oshibkoy — sm. /tmp/pacstrap.log'); sys.exit(1)
    ok('Bazovaya sistema i drayvery ustanovleny')

def step5_fstab():
    step(5, TOTAL, 'fstab')
    sh('bash -c "genfstab -U /mnt >> /mnt/etc/fstab"', quiet=True)
    if open('/mnt/etc/fstab').read().strip():
        ok('/etc/fstab zapisan')

def step6_locale():
    step(6, TOTAL, 'Russkiy yazyk i klaviatura')
    loc = '/mnt/etc/locale.gen'
    s = open(loc).read()
    s = re.sub(r'#\s*ru_RU\.UTF-8', 'ru_RU.UTF-8', s)
    s = re.sub(r'#\s*en_US\.UTF-8', 'en_US.UTF-8', s)
    open(loc, 'w').write(s)
    if spinner_run(['arch-chroot', '/mnt', 'locale-gen'], 'locale-gen') != 0:
        err('locale-gen upal'); sys.exit(1)
    open('/mnt/etc/locale.conf', 'w').write('LANG=ru_RU.UTF-8\n')
    ok('Yazyk sistemy: ru_RU.UTF-8')
    open('/mnt/etc/vconsole.conf', 'w').write('KEYMAP=ru\nFONT=ter-c16b\n')
    ok('Konsol (TTY): rascladka ru, shrift Terminus (peremyuchenie: CapsLock)')
    os.makedirs('/mnt/etc/X11/xorg.conf.d', exist_ok=True)
    kb = ('Section "InputClass"\n'
          '    Identifier "system-keyboard"\n'
          '    MatchIsKeyboard "on"\n'
          '    Option "XkbLayout" "us,ru"\n'
          '    Option "XkbOptions" "grp:alt_shift_toggle"\n'
          'EndSection\n')
    open('/mnt/etc/X11/xorg.conf.d/00-keyboard.conf', 'w').write(kb)
    ok('Grafika: us+ru, pereklyuchenie Alt+Shift (vstupit v silu s X)')
    tz = ask('Chasovoy poyas', 'Europe/Kirov')
    if sh(['arch-chroot', '/mnt', 'ln', '-sf', '/usr/share/zoneinfo/%s' % tz,
           '/etc/localtime']) != 0:
        err('Takoy poyas ne nayden'); sys.exit(1)
    sh(['arch-chroot', '/mnt', 'hwclock', '--systohc'])
    ok('Chasovoy poyas: %s' % tz)

def step7_network_cfg():
    step(7, TOTAL, 'Set v sisteme')
    host = ask('Imya hosta', 'ospython')
    open('/mnt/etc/hostname', 'w').write(host + '\n')
    open('/mnt/etc/hosts', 'w').write(
        '127.0.0.1\tlocalhost\n::1\t\tlocalhost\n127.0.1.1\t%s.localdomain %s\n' % (host, host))
    ok('Host: %s' % host)
    sh(['arch-chroot', '/mnt', 'systemctl', 'enable', 'iwd', 'systemd-resolved'])
    ok('iwd + systemd-resolved vklyucheny (zapuskat budut sami)')
    if os.path.islink('/mnt/etc/resolv.conf') or os.path.exists('/mnt/etc/resolv.conf'):
        os.remove('/mnt/etc/resolv.conf')
    sh(['ln', '-sf', '/run/systemd/resolve/stub-resolv.conf', '/mnt/etc/resolv.conf'])
    ok('DNS pereadresovan na systemd-resolved')

def step8_users():
    step(8, TOTAL, 'Polzovateli i sudo')
    rp = ask_pass('Parol dlya root')
    sh(['bash', '-c', 'echo root:%s | arch-chroot /mnt chpasswd' % rp], quiet=True)
    ok('Parol root ustanovlen')
    u = ask('Imya polzovatelya', 'user')
    sh(['arch-chroot', '/mnt', 'useradd', '-m', '-G', 'wheel', '-s', '/bin/bash', u])
    up = ask_pass('Parol dlya %s' % u)
    sh(['bash', '-c', 'echo %s:%s | arch-chroot /mnt chpasswd' % (u, up)], quiet=True)
    sud = '/mnt/etc/sudoers'
    s = open(sud).read()
    s = s.replace('# %wheel ALL=(ALL:ALL) ALL', '%wheel ALL=(ALL:ALL) ALL')
    open(sud, 'w').write(s)
    ok('Polzovatel %s sozdan, sudo dlya wheel vklyuchen' % u)

def step9_boot(part2):
    step(9, TOTAL, 'Zagruzchik systemd-boot')
    if spinner_run(['arch-chroot', '/mnt', 'bootctl', 'install'], 'bootctl install') != 0:
        err('bootctl upal — proverte, chto EFI smontirovan v /mnt/boot'); sys.exit(1)
    open('/mnt/boot/loader/loader.conf', 'w').write('default 001-arch\ntimeout 5\n')
    pu = subprocess.check_output(['blkid', '-s', 'PARTUUID', '-o', 'value', part2]).decode().strip()
    ent = ('title   Arch Linux\n'
           'linux   /vmlinuz-linux\n'
           'initrd  /intel-ucode.img\n'
           'initrd  /initramfs-linux.img\n'
           'options root=PARTUUID=%s rw\n' % pu)
    open('/mnt/boot/loader/entries/001-arch.conf', 'w').write(ent)
    ok('Zapisi 001-arch sozdana (PARTUUID %s, intel-ucode podhvatyen)' % pu)

def final():
    print()
    hr('═', C.R)
    print(C.R + C.B + '  ITOG'.center(W) + C.N)
    print()
    checks = [
        ('Bazovaya sistema',   os.path.exists('/mnt/usr/bin/pacman')),
        ('fstab',              os.path.getsize('/mnt/etc/fstab') > 10),
        ('Russkiy yazyk',      'ru_RU' in open('/mnt/etc/locale.conf').read()),
        ('Alt+Shift (X)',      os.path.exists('/mnt/etc/X11/xorg.conf.d/00-keyboard.conf')),
        ('TTY: ru + Terminus', os.path.exists('/mnt/etc/vconsole.conf')),
        ('Set (iwd + DNS)',    os.path.exists('/mnt/etc/systemd/system/multi-user.target.wants/iwd.service')),
        ('Polzovatel',         os.path.exists('/mnt/home')),
        ('Zagruzchik',         os.path.exists('/mnt/boot/loader/entries/001-arch.conf')),
    ]
    for name, good in checks:
        print('  ' + (C.G + '[OK]' if good else C.R + '[XX]') + C.N + ' ' + name)
    print()
    if all(g for _, g in checks):
        print(C.G + C.B + '  GOTOV'.center(W) + C.N)
        print(C.WH + '  Posle perezagruzki: vhod pod polzovatelem, dalee — skript 02'.center(W) + C.N)
    else:
        print(C.Y + C.B + '  EST PROBLEMY — sm. [XX] vyshe'.center(W) + C.N)
    print()
    if ask('Perezagruzit seychas? [y/N]').lower() == 'y':
        sh(['reboot'])
    hr('═', C.R)

def main():
    banner()
    step1_env()
    step2_network()
    part2 = step3_disk()
    step4_pacstrap()
    step5_fstab()
    step6_locale()
    step7_network_cfg()
    step8_users()
    step9_boot(part2)
    final()

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\n' + C.Y + '[!!]' + C.N + ' Prervano polzovatelem')
        sys.exit(130)
