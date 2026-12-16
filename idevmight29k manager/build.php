#!/usr/bin/env php
<?php
declare(strict_types=1);

/**
 * iDevMight29K Control Tower — Single-Source-of-Truth PHP + Tailwind Static Site Builder.
 * Compiles pure static HTML, minified Tailwind v4 CSS, JSON-LD Knowledge Graph,
 * sitemap.xml, robots.txt, rss.xml (blog), and vercel.json directly into all 5 repos.
 *
 * Usage:
 *   php build.php                    # Build ALL 5 sites cleanly
 *   php build.php idevmight29k       # Build a single site
 */

$ROOT = __DIR__;
require_once $ROOT . '/templates/partials/helpers.php';
require_once $ROOT . '/templates/partials/icons.php';

$eco        = load_json($ROOT . '/data/ecosystem.json');
$team       = load_json($ROOT . '/data/team.json');
$focusAreas = load_json($ROOT . '/data/focus_areas.json');
$projects   = load_json($ROOT . '/data/projects.json');
$posts      = load_json($ROOT . '/data/posts_index.json');

$reposRoot = rtrim($eco['repos_root'], '/');
$twBin     = $ROOT . '/node_modules/.bin/tailwindcss';
if (!is_executable($twBin)) {
    fwrite(STDERR, "[!] Tailwind CLI not found at {$twBin}. Run `npm install` first.\n");
    exit(1);
}

$allSiteKeys = ['idevmight29k', 'idevmight29kblog', 'mphathisim', 'siyapk', 'vongaim'];
$requested   = array_slice($argv, 1);
$targets     = empty($requested) ? $allSiteKeys : $requested;

// Compile ONE shared minified Tailwind CSS file across all templates/
$cssBuildDir = $ROOT . '/.build_cache';
if (!is_dir($cssBuildDir)) {
    mkdir($cssBuildDir, 0775, true);
}
$compiledCss = $cssBuildDir . '/site.css';
$twCmd = sprintf(
    '%s -i %s -o %s --minify 2>&1',
    escapeshellarg($twBin),
    escapeshellarg($ROOT . '/styles/input.css'),
    escapeshellarg($compiledCss)
);
$twOut = [];
$twCode = 0;
exec($twCmd, $twOut, $twCode);
if ($twCode !== 0 || !is_file($compiledCss)) {
    fwrite(STDERR, "[!] Tailwind CSS compilation failed:\n" . implode("\n", $twOut) . "\n");
    exit(1);
}
$cssKb = round(filesize($compiledCss) / 1024, 1);
echo "[✓] Compiled shared minified Tailwind CSS -> {$cssKb} KB\n";

function render_template(string $tplFile, array $vars): string {
    extract($vars, EXTR_SKIP);
    ob_start();
    require $tplFile;
    return (string) ob_get_clean();
}

function write_seo_and_assets(string $repoDir, string $siteUrl, array $urls, string $root, string $compiledCss): void {
    $assetsDir = $repoDir . '/assets';
    if (!is_dir($assetsDir)) {
        mkdir($assetsDir, 0775, true);
    }
    copy($compiledCss, $assetsDir . '/site.css');
    foreach (['site.js', 'logo.svg', 'og-card.svg'] as $asset) {
        $src = $root . '/assets/' . $asset;
        if (is_file($src)) {
            copy($src, $assetsDir . '/' . $asset);
        }
    }
    // Universal PNG Open Graph banner (WhatsApp, LinkedIn, X, Facebook)
    $ogPngSrc = $root . '/assets/brand_pack/idevmight29k-og-1200x630.png';
    if (is_file($ogPngSrc)) {
        copy($ogPngSrc, $assetsDir . '/og-card.png');
    }

    $base = rtrim($siteUrl, '/');
    file_put_contents($repoDir . '/robots.txt', "User-agent: *\nAllow: /\n\nSitemap: {$base}/sitemap.xml\n");

    $today = date('Y-m-d');
    $xml = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n";
    $xml .= "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">\n";
    foreach ($urls as $u) {
        $loc  = e($u['loc']);
        $prio = e($u['priority'] ?? '0.8');
        $freq = e($u['changefreq'] ?? 'weekly');
        $mod  = e($u['lastmod'] ?? $today);
        $xml .= "  <url>\n";
        $xml .= "    <loc>{$loc}</loc>\n";
        $xml .= "    <lastmod>{$mod}</lastmod>\n";
        $xml .= "    <changefreq>{$freq}</changefreq>\n";
        $xml .= "    <priority>{$prio}</priority>\n";
        $xml .= "  </url>\n";
    }
    $xml .= "</urlset>\n";
    file_put_contents($repoDir . '/sitemap.xml', $xml);

    $vercel = [
        'cleanUrls'     => true,
        'trailingSlash' => false,
        'headers'       => [
            [
                'source'  => '/assets/(.*)',
                'headers' => [
                    ['key' => 'Cache-Control', 'value' => 'public, max-age=31536000, immutable'],
                ],
            ],
            [
                'source'  => '/(.*)',
                'headers' => [
                    ['key' => 'X-Content-Type-Options', 'value' => 'nosniff'],
                    ['key' => 'Referrer-Policy', 'value' => 'strict-origin-when-cross-origin'],
                ],
            ],
        ],
    ];
    file_put_contents(
        $repoDir . '/vercel.json',
        json_encode($vercel, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES) . "\n"
    );
}

function write_blog_rss(string $repoDir, array $eco, array $posts, array $teamMap): void {
    $blogCfg = $eco['sites']['idevmight29kblog'];
    $base    = rtrim($blogCfg['url'], '/');
    $rss  = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n";
    $rss .= "<rss version=\"2.0\">\n<channel>\n";
    $rss .= "  <title>" . e($blogCfg['title']) . "</title>\n";
    $rss .= "  <link>{$base}/</link>\n";
    $rss .= "  <description>" . e($blogCfg['description']) . "</description>\n";
    $rss .= "  <language>en</language>\n";
    foreach ($posts as $p) {
        $link = "{$base}/posts/" . rawurlencode($p['slug']) . '/';
        $pub  = date(DATE_RSS, strtotime($p['date'] . ' 09:00:00 UTC'));
        $auth = $teamMap[$p['author']]['name'] ?? 'iDevMight29K';
        $rss .= "  <item>\n";
        $rss .= "    <title>" . e($p['title']) . "</title>\n";
        $rss .= "    <link>{$link}</link>\n";
        $rss .= "    <guid>{$link}</guid>\n";
        $rss .= "    <pubDate>{$pub}</pubDate>\n";
        $rss .= "    <category>" . e($p['topic']) . "</category>\n";
        $rss .= "    <description>" . e($p['excerpt'] . " — By {$auth}") . "</description>\n";
        $rss .= "  </item>\n";
    }
    $rss .= "</channel>\n</rss>\n";
    file_put_contents($repoDir . '/rss.xml', $rss);
}

$sharedVars = [
    'eco'        => $eco,
    'team'       => $team,
    'focusAreas' => $focusAreas,
    'projects'   => $projects,
    'posts'      => $posts,
];
$teamMap = team_by_id($team);
$memberBySiteKey = [];
foreach ($team as $m) {
    $memberBySiteKey[$m['site_key']] = $m;
}

foreach ($targets as $siteKey) {
    if (!isset($eco['sites'][$siteKey])) {
        fwrite(STDERR, "[!] Unknown site key: {$siteKey}\n");
        exit(1);
    }
    $siteCfg = $eco['sites'][$siteKey];
    $repoDir = $reposRoot . '/' . $siteCfg['repo'];
    if (!is_dir($repoDir)) {
        fwrite(STDERR, "[!] Repo directory not found: {$repoDir}\n");
        exit(1);
    }

    if ($siteKey === 'idevmight29k') {
        $html = render_template($ROOT . '/templates/hub/index.php', $sharedVars);
        file_put_contents($repoDir . '/index.html', $html);
        write_seo_and_assets(
            $repoDir,
            $siteCfg['url'],
            [['loc' => rtrim($siteCfg['url'], '/') . '/', 'priority' => '1.0', 'changefreq' => 'weekly']],
            $ROOT,
            $compiledCss
        );
        echo "[✓] Built idevmight29k (Hub) -> {$repoDir}/index.html\n";

    } elseif ($siteKey === 'idevmight29kblog') {
        $indexHtml = render_template($ROOT . '/templates/blog/index.php', $sharedVars);
        file_put_contents($repoDir . '/index.html', $indexHtml);

        $sitemapUrls = [
            ['loc' => rtrim($siteCfg['url'], '/') . '/', 'priority' => '1.0', 'changefreq' => 'weekly'],
        ];
        foreach ($posts as $p) {
            $mdPath = $ROOT . '/data/posts/' . $p['slug'] . '.md';
            $mdText = is_file($mdPath) ? (string) file_get_contents($mdPath) : $p['excerpt'];
            $articleHtml = render_markdown($mdText);
            $postDir = $repoDir . '/posts/' . $p['slug'];
            if (!is_dir($postDir)) {
                mkdir($postDir, 0775, true);
            }
            $postHtml = render_template(
                $ROOT . '/templates/blog/post.php',
                array_merge($sharedVars, ['currentPost' => $p, 'articleHtml' => $articleHtml])
            );
            file_put_contents($postDir . '/index.html', $postHtml);
            $sitemapUrls[] = [
                'loc'        => rtrim($siteCfg['url'], '/') . '/posts/' . $p['slug'] . '/',
                'lastmod'    => $p['date'],
                'priority'   => '0.9',
                'changefreq' => 'monthly',
            ];
        }
        write_seo_and_assets($repoDir, $siteCfg['url'], $sitemapUrls, $ROOT, $compiledCss);
        write_blog_rss($repoDir, $eco, $posts, $teamMap);
        echo "[✓] Built idevmight29kblog (Blog + " . count($posts) . " articles + rss.xml) -> {$repoDir}/\n";

    } elseif (isset($memberBySiteKey[$siteKey])) {
        $member = $memberBySiteKey[$siteKey];
        $html = render_template(
            $ROOT . '/templates/member/index.php',
            array_merge($sharedVars, ['member' => $member])
        );
        file_put_contents($repoDir . '/index.html', $html);
        write_seo_and_assets(
            $repoDir,
            $siteCfg['url'],
            [['loc' => rtrim($siteCfg['url'], '/') . '/', 'priority' => '1.0', 'changefreq' => 'weekly']],
            $ROOT,
            $compiledCss
        );
        echo "[✓] Built {$siteKey} ({$member['name']} — {$member['role']}) -> {$repoDir}/index.html\n";
    }
}
echo "\n[✓] All requested sites compiled cleanly! (Nothing pushed yet — verify locally first.)\n";
