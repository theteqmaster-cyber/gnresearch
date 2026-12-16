<?php
/**
 * api.php — Backend API for MSpot x Okum Wrapped 2026
 *
 * Actions:
 *   - data    (default): Returns cached wrapped_2026.json (auto-builds if absent)
 *   - refresh          : Runs wrapped_engine.py to refresh live stats from DBs
 *   - stream           : Safe HTTP-Range audio stream fallback for Okum-only tracks
 *   - art              : Safe cached cover art fallback for Okum-only tracks
 */

require_once('/var/www/html/ci_guard.php');

$BASE_DIR    = realpath(__DIR__ . '/..') ?: dirname(__DIR__);
$DATA_JSON   = $BASE_DIR . '/data/wrapped_2026.json';
$ENGINE_PY   = $BASE_DIR . '/wrapped_engine.py';
$OKUM_DB     = '/home/mphatic/.local/share/okum/okum.db';
$ART_DIRS    = [
    '/home/mphatic/.local/share/okum/cover_art',
    '/var/www/html/mspot/cache/art',
];

$action = (string)($_GET['action'] ?? $_POST['action'] ?? 'data');

// Cover art is publicly readable like /mspot/art.php so <img crossorigin="anonymous">
// and HTML5 Canvas poster exports never hit 401 on Okum-only tracks.
if ($action !== 'art') {
    require_once('/var/www/html/ci_guard.php');
}

function lookupOkumTrackPath(string $okumDb, string $okumId): ?array {
    if ($okumId === '' || !is_file($okumDb) || !is_readable($okumDb)) {
        return null;
    }
    try {
        $pdo = new PDO('sqlite:file:' . $okumDb . '?mode=ro');
        $stmt = $pdo->prepare('SELECT id, filepath, filename, ext FROM music_tracks WHERE id = ? LIMIT 1');
        $stmt->execute([$okumId]);
        $row = $stmt->fetch(PDO::FETCH_ASSOC);
        if (!$row || empty($row['filepath']) || !is_file($row['filepath']) || !is_readable($row['filepath'])) {
            return null;
        }
        $real = realpath($row['filepath']) ?: $row['filepath'];
        // Strict allowlist of local music roots
        $allowedPrefixes = [
            '/mnt/ssd_e/',
            '/home/mphatic/Music/',
            '/home/mphatic/music/',
            '/home/mphatic/Downloads/',
            '/home/mphatic/downloads/',
            '/home/mphatic/.local/share/Euro Truck Simulator 2/',
            '/home/mphatic/.local/share/ets2/',
        ];
        $ok = false;
        foreach ($allowedPrefixes as $pref) {
            if (strpos($real, $pref) === 0) {
                $ok = true;
                break;
            }
        }
        if (!$ok) {
            return null;
        }
        $row['real_path'] = $real;
        return $row;
    } catch (Throwable $e) {
        return null;
    }
}

function sendProceduralVinylSvg(string $seed): void {
    $hashInt = hexdec(substr(md5($seed), 0, 8));
    $h1 = $hashInt % 360;
    $h2 = ($h1 + 48) % 360;
    header('Content-Type: image/svg+xml');
    header('Cache-Control: public, max-age=604800');
    echo '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300">'
        . '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        . "<stop offset=\"0%\" stop-color=\"hsl({$h1},78%,56%)\"/>"
        . "<stop offset=\"100%\" stop-color=\"hsl({$h2},82%,34%)\"/>"
        . '</linearGradient></defs>'
        . '<rect width="300" height="300" rx="24" fill="url(#g)"/>'
        . '<circle cx="150" cy="150" r="96" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="4"/>'
        . '<circle cx="150" cy="150" r="56" fill="none" stroke="rgba(255,255,255,0.18)" stroke-width="3"/>'
        . '<circle cx="150" cy="150" r="24" fill="rgba(10,14,26,0.88)"/>'
        . '</svg>';
}

if ($action === 'art') {
    $okumId = trim((string)($_GET['okum_id'] ?? ''));
    $track = lookupOkumTrackPath($OKUM_DB, $okumId);
    if (!$track) {
        sendProceduralVinylSvg($okumId ?: 'wrapped');
        exit;
    }
    $hash = md5($track['real_path']);
    foreach ($ART_DIRS as $dir) {
        foreach (['jpg' => 'image/jpeg', 'png' => 'image/png', 'webp' => 'image/webp'] as $ext => $mime) {
            $cand = $dir . '/' . $hash . '.' . $ext;
            if (is_file($cand) && filesize($cand) > 256) {
                header('Content-Type: ' . $mime);
                header('Content-Length: ' . filesize($cand));
                header('Cache-Control: public, max-age=604800');
                readfile($cand);
                exit;
            }
        }
    }
    sendProceduralVinylSvg($track['real_path']);
    exit;
}

if ($action === 'stream') {
    $okumId = trim((string)($_GET['okum_id'] ?? ''));
    $track = lookupOkumTrackPath($OKUM_DB, $okumId);
    if (!$track) {
        http_response_code(404);
        header('Content-Type: text/plain');
        echo 'Track not found';
        exit;
    }
    $realPath = $track['real_path'];
    $ext = strtolower(ltrim((string)($track['ext'] ?: pathinfo($realPath, PATHINFO_EXTENSION)), '.'));
    $mimeMap = [
        'mp3'  => 'audio/mpeg',
        'm4a'  => 'audio/mp4',
        'opus' => 'audio/ogg; codecs=opus',
        'ogg'  => 'audio/ogg',
        'aac'  => 'audio/aac',
        'wav'  => 'audio/wav',
        'flac' => 'audio/flac',
        'webm' => 'audio/webm',
    ];
    $mime = $mimeMap[$ext] ?? 'audio/mpeg';
    $fileSize = (int)filesize($realPath);

    header('Content-Type: ' . $mime);
    header('Accept-Ranges: bytes');
    header('Cache-Control: private, max-age=3600');

    if (isset($_SERVER['HTTP_RANGE'])) {
        list(, $range) = explode('=', $_SERVER['HTTP_RANGE'], 2);
        if (strpos($range, ',') !== false) {
            $range = explode(',', $range, 2)[0];
        }
        list($startStr, $endStr) = explode('-', $range, 2);
        $start = ($startStr === '') ? 0 : intval($startStr);
        $end   = ($endStr === '') ? ($fileSize - 1) : min($fileSize - 1, intval($endStr));
        if ($start > $end || $start >= $fileSize) {
            header('HTTP/1.1 416 Requested Range Not Satisfiable');
            header("Content-Range: bytes */$fileSize");
            exit;
        }
        $length = $end - $start + 1;
        header('HTTP/1.1 206 Partial Content');
        header("Content-Range: bytes $start-$end/$fileSize");
        header('Content-Length: ' . $length);

        $fh = fopen($realPath, 'rb');
        fseek($fh, $start);
        $remaining = $length;
        while ($remaining > 0 && !feof($fh)) {
            if (connection_aborted()) break;
            $chunk = fread($fh, min(32768, $remaining));
            if ($chunk === false || $chunk === '') break;
            echo $chunk;
            flush();
            $remaining -= strlen($chunk);
        }
        fclose($fh);
        exit;
    }

    header('Content-Length: ' . $fileSize);
    readfile($realPath);
    exit;
}

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store, no-cache, must-revalidate');

if ($action === 'refresh' || !is_file($DATA_JSON)) {
    $cmd = 'python3 ' . escapeshellarg($ENGINE_PY) . ' 2>&1';
    $out = [];
    $code = 0;
    @exec($cmd, $out, $code);
    if ($code !== 0 && !is_file($DATA_JSON)) {
        http_response_code(500);
        echo json_encode([
            'ok' => false,
            'error' => 'Failed to generate Wrapped 2026 snapshot',
            'detail' => implode("\n", array_slice($out, -5)),
        ]);
        exit;
    }
}

if (!is_file($DATA_JSON)) {
    http_response_code(503);
    echo json_encode(['ok' => false, 'error' => 'Wrapped snapshot not found']);
    exit;
}

echo file_get_contents($DATA_JSON);

