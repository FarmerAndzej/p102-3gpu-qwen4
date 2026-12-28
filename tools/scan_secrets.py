#!/usr/bin/env python3
"""Skaner sekretów i danych środowiskowych przed publikacją repozytorium (tylko odczyt, nie drukuje wartości).

  python3 tools/scan_secrets.py --root . --key-file ~/.config/machina/api.key --mask-term NAZWA_KONTA [--env-key-from-pid PID:NAZWA_ZMIENNEJ]

Sprawdza: (1) czy znane żywe klucze występują w plikach i w historii gita, (2) wzorce tokenów/Bearer/kluczy prywatnych,
(3) adresy Tailscale/LAN, ścieżki domowe, nazwy kont i hostów, nietestowe adresy e-mail.
Kod wyjścia 1, jeśli znaleziono cokolwiek z tej listy, także ostrzeżenie. Sprawdza też autorów commitów.
"""
import argparse
import pathlib
import re
import subprocess
import sys

PAT = {
    'bearer': r'Bearer\s+(?!<API_KEY>)[A-Za-z0-9_\-\.]{20,}',
    'klucz_w_przypisaniu': r'(?i)(api[_-]?key|secret|token|passwd|password)["\']?\s*[:=]\s*["\']?[A-Za-z0-9_\-/+]{20,}',
    'tokeny_znane': r'\b(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|hf_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16})\b',
    'klucz_prywatny': r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
    'ip_tailscale': r'\b100\.(?!64\.0\.0\b)(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+\b',
    'ip_lan': r'\b192\.168\.(?!0\.0/)\d+\.\d+\b',
    'sciezka_domowa': r'/home/(?!<USER>)[a-z][\w.-]*',
    'uuid_karty': r'\bGPU-[0-9a-f]{8}-[0-9a-f]{4}-',
    'email_nietestowy': r'[\w.+-]+@(?!example\.|localhost|anthropic\.com|users\.noreply\.github\.com|invalid)[\w-]+(\.[\w-]+)+',
}
CRITICAL = {'bearer', 'tokeny_znane', 'klucz_prywatny', 'klucz_w_przypisaniu'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--key-file', action='append', default=[])
    ap.add_argument('--env-key-from-pid', action='append', default=[], help='PID:ZMIENNA')
    ap.add_argument('--mask-term', action='append', default=[], help='nazwa konta/hosta, która nie może wystąpić')
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    known = {}
    for f in a.key_file:
        try:
            v = pathlib.Path(f).expanduser().read_text().strip()
            if len(v) >= 16: known[pathlib.Path(f).name] = v
        except OSError:
            pass
    for spec in a.env_key_from_pid:
        pid, var = spec.split(':')
        try:
            for e in open(f'/proc/{pid}/environ', 'rb').read().split(b'\0'):
                if e.startswith(var.encode() + b'='): known[f'{var}(pid)'] = e.split(b'=', 1)[1].decode()
        except OSError:
            pass
    rx = {k: re.compile(v) for k, v in PAT.items()}
    terms = {t: re.compile(re.escape(t)) for t in a.mask_term}
    crit, warn, kh, n = 0, {}, {}, 0
    for p in root.rglob('*'):
        if not p.is_file() or '.git' in p.parts or p.stat().st_size > 20_000_000:
            continue
        n += 1
        t = p.read_text(errors='ignore')
        rel = str(p.relative_to(root))
        for k, v in known.items():
            if v in t: kh.setdefault(k, []).append(rel)
        for k, r in rx.items():
            c = len(r.findall(t))
            if c: warn.setdefault(k, {})[rel] = c
        for k, r in terms.items():
            c = len(r.findall(t))
            if c: warn.setdefault('termin:' + 'MASK', {})[rel] = c
    print(f'przeskanowano plików: {n}; znanych kluczy do wyszukania: {len(known)}')
    for k in known:
        h = subprocess.run(['git', '-C', str(root), 'log', '--all', '-S' + known[k], '--oneline'], capture_output=True, text=True).stdout.strip()
        print(f'  historia gita, {k}:', h or 'brak')
    print('ZNANE KLUCZE w plikach:', kh or 'brak')
    for k, d in warn.items():
        sev = 'KRYTYCZNE' if k in CRITICAL else 'ostrzeżenie'
        print(f'  [{sev}] {k}: {len(d)} plików', dict(list(sorted(d.items(), key=lambda x: -x[1]))[:3]))
        if k in CRITICAL: crit += 1
    log = subprocess.run(['git', '-C', str(root), 'log', '--all', '--format=%an %ae %cn %ce %B'], capture_output=True, text=True).stdout
    bad_log = any(r.search(log) for r in [*terms.values(), *rx.values()])
    print('autorzy i opisy commitów:', 'BŁĄD' if bad_log else 'czysto')
    bad = kh or warn or bad_log
    print('WYNIK:', 'BŁĄD (klucze lub tokeny)' if (kh or crit) else 'BŁĄD (dane prywatne)' if bad else 'czysto')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
