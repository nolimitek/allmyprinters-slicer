<?php
// Snapmaker U1: OrcaSlicers U1-Profile durch die des Herstellers ersetzen (18.12.2026, s. tools/import_snapmaker_u1.py).
// Läuft beim Bauen: löscht im Snapmaker-Ordner jedes Profil, dessen Name „U1“ enthält, und legt docker/snapmaker-u1 hinein.
// Bricht ab, wenn danach ein Profil von etwas erbt, das es nicht mehr gibt, oder ein Name doppelt vorkommt.
[$_, $dst, $src] = $argv;
$gone = $names = [];
// Lücken, die OrcaSlicer schon vorher hat (z. B. „PolyTerra J1 PLA“ → „PolyTerra PLA @base“), zählen nicht
$miss = function (string $k) use ($dst): array {
    $idx = []; $dup = [];
    foreach (array_merge(glob("$dst/$k/*.json") ?: [], glob("$dst/$k/*/*.json") ?: []) as $f) {
        $d = json_decode((string)file_get_contents($f), true);
        if (!is_array($d) || empty($d['name'])) continue;
        if (isset($idx[$d['name']])) $dup[] = "doppelt: {$d['name']}";
        $idx[$d['name']] = $d;
    }
    $out = $dup;
    foreach ($idx as $n => $d) foreach (array_merge([(string)($d['inherits'] ?? '')], (array)($d['include'] ?? [])) as $p)
        if ($p !== '' && !isset($idx[$p])) $out[] = "$n erbt von fehlendem $p";
    return [$out, $idx];
};
foreach (['process', 'filament'] as $k) {   // Druckerprofil bleibt das von OrcaSlicer (s. tools/import_snapmaker_u1.py)
    [$before] = $miss($k);
    foreach (array_merge(glob("$dst/$k/*.json") ?: [], glob("$dst/$k/*/*.json") ?: []) as $f) {
        $d = json_decode((string)file_get_contents($f), true);
        if (is_array($d) && str_contains((string)($d['name'] ?? ''), 'U1')) { unlink($f); $gone[$k] = ($gone[$k] ?? 0) + 1; }
    }
    foreach (glob("$src/$k/*.json") ?: [] as $f) {
        $to = "$dst/$k/u1-" . basename($f);
        if (file_exists($to) || !copy($f, $to)) { fwrite(STDERR, "kann nicht kopieren: $f\n"); exit(1); }
    }
    [$after, $idx] = $miss($k);
    $new = array_diff($after, $before);
    if ($new) { fwrite(STDERR, "$k: " . implode("\n", $new) . "\n"); exit(1); }
    $names[$k] = count(array_filter(array_keys($idx), fn($n) => str_contains($n, 'U1')));
}
echo 'U1-Profile ersetzt: entfernt ' . json_encode($gone) . ', jetzt ' . json_encode($names) . "\n";
