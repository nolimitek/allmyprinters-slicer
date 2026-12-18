#!/usr/bin/env python3
"""Snapmaker U1: die Profile des Herstellers (Snapmaker Orca) statt der U1-Profile aus OrcaSlicer (18.12.2026).

Anlass: Facebook-Gruppe Snapmaker U1, „schlechte Qualität mit den Standardeinstellungen“. Vergleich mit Snapmaker Orca 2.4.2:
OrcaSlicers „Snapmaker PLA @U1“ erzwingt Pressure Advance 0.02, Bett 55 °C, Arachne … — Snapmaker selbst nicht.

Aufruf:  python3 -I tools/import_snapmaker_u1.py <entpackter Profilordner von Snapmaker Orca, …/resources/profiles/Snapmaker> <Version>
Schreibt docker/snapmaker-u1/{process,filament}/*.json + SOURCE.txt. Das Dockerfile tauscht damit beim Bauen die
U1-Profile aus (docker/u1-swap.php). Übernommen wird jedes Profil, dessen Name „U1“ enthält, dazu alles, wovon es erbt
(inherits/include). Grundprofile, die OrcaSlicer unter gleichem Namen mit ANDEREM Inhalt hat und die auch andere Snapmaker-
Drucker nutzen (fdm_filament_common), bekommen den Zusatz „ @U1“ — so bleiben J1, A350, Artisan … unverändert.
Das DRUCKERPROFIL bleibt das von OrcaSlicer: Snapmakers Start-G-Code nutzt Variablen ihrer eigenen Orca-Fassung
(chamber_cooling_mode …), OrcaSlicer bricht damit ab („Parsing error … Not a variable name“). Die Druckerwerte (Tempo,
Beschleunigung, Rückzug, Z-Hop) sind in beiden gleich (geprüft 18.12.2026). Übernommen werden nur Prozess und Filament.
"""
import json, glob, os, sys, shutil

KINDS = ('process', 'filament')
RENAME = {'filament': {'fdm_filament_common': 'fdm_filament_common @U1'}}

src, ver = sys.argv[1], sys.argv[2]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docker', 'snapmaker-u1')
idx = {}
for kind in KINDS:
    idx[kind] = {}
    for f in sorted(glob.glob(f'{src}/{kind}/*.json') + glob.glob(f'{src}/{kind}/*/*.json')):
        d = json.load(open(f, encoding='utf-8-sig'))
        if isinstance(d, dict) and d.get('name'): idx[kind].setdefault(d['name'], d)

need = {k: set() for k in idx}
def walk(kind, n):
    if n in need[kind]: return
    if n not in idx[kind]: sys.exit(f'fehlt im Snapmaker-Ordner: {kind}/{n}')
    need[kind].add(n); d = idx[kind][n]
    if d.get('inherits'): walk(kind, d['inherits'])
    for i in d.get('include') or []: walk(kind, i)
for kind in idx:
    for n in list(idx[kind]):
        if 'U1' in n: walk(kind, n)

if os.path.isdir(out): shutil.rmtree(out)
cnt = {}
for kind in need:
    os.makedirs(f'{out}/{kind}')
    ren = RENAME.get(kind, {})
    for n in sorted(need[kind]):
        d = dict(idx[kind][n])
        d['name'] = ren.get(n, n)
        if d.get('inherits') in ren: d['inherits'] = ren[d['inherits']]
        if d.get('include'): d['include'] = [ren.get(i, i) for i in d['include']]
        fn = d['name'].replace('/', '_') + '.json'
        with open(f'{out}/{kind}/{fn}', 'w', encoding='utf-8') as fh: json.dump(d, fh, ensure_ascii=False, indent=4)
    cnt[kind] = len(need[kind])
with open(f'{out}/SOURCE.txt', 'w') as fh:
    fh.write(f'Snapmaker Orca {ver} (https://github.com/Snapmaker/OrcaSlicer, AGPL-3.0), resources/profiles/Snapmaker\n'
             f'U1-Profile und ihre Grundprofile: {cnt}. Umbenannt: {RENAME}. Druckerprofil bleibt das von OrcaSlicer.\n'
             'Erzeugt mit tools/import_snapmaker_u1.py.\n')
print(cnt)
