<?php
declare(strict_types=1);

function e(string $s): string {
    return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function load_json(string $path): array {
    $raw = file_get_contents($path);
    if ($raw === false) {
        throw new RuntimeException("Could not read JSON: {$path}");
    }
    $data = json_decode($raw, true, 512, JSON_THROW_ON_ERROR);
    return is_array($data) ? $data : [];
}

function team_by_id(array $team): array {
    $map = [];
    foreach ($team as $m) {
        $map[$m['id']] = $m;
    }
    return $map;
}

function person_schema_id(array $member): string {
    return !empty($member['person_id'])
        ? $member['person_id']
        : rtrim($member['url'], '/') . '/#person';
}

function _inline_md(string $line): string {
    $s = e($line);
    // Links [text](https://...)
    $s = preg_replace(
        '/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/',
        '<a href="$2" target="_blank" rel="noopener" class="font-medium text-emerald-700 dark:text-emerald-400 underline decoration-emerald-400/50 underline-offset-4 hover:decoration-emerald-600">$1</a>',
        $s
    );
    // Bold **text**
    $s = preg_replace('/\*\*([^*]+)\*\*/', '<strong class="font-semibold text-slate-950 dark:text-white">$1</strong>', $s);
    // Italic *text*
    $s = preg_replace('/(?<!\*)\*([^*]+)\*(?!\*)/', '<em class="italic">$1</em>', $s);
    // Inline code `code`
    $s = preg_replace('/`([^`]+)`/', '<code class="font-mono-label text-[13px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-emerald-800 dark:text-emerald-300">$1</code>', $s);
    return $s;
}

/**
 * Clean, lightweight Markdown -> styled HTML renderer for static blog articles.
 */
function render_markdown(string $md): string {
    $lines = preg_split("/\r?\n/", trim($md));
    $html = [];
    $inList = false;
    $para = [];

    $flushPara = function () use (&$para, &$html) {
        if (!empty($para)) {
            $html[] = '<p class="text-base sm:text-[17px] text-slate-700 dark:text-slate-300 leading-8">' . _inline_md(implode(' ', $para)) . '</p>';
            $para = [];
        }
    };
    $closeList = function () use (&$inList, &$html) {
        if ($inList) {
            $html[] = '</ul>';
            $inList = false;
        }
    };

    foreach ($lines as $rawLine) {
        $line = trim($rawLine);
        if ($line === '') {
            $flushPara();
            $closeList();
            continue;
        }
        if (str_starts_with($line, '### ')) {
            $flushPara();
            $closeList();
            $html[] = '<h3 class="font-display font-bold text-xl text-slate-950 dark:text-white pt-4">' . _inline_md(substr($line, 4)) . '</h3>';
        } elseif (str_starts_with($line, '## ')) {
            $flushPara();
            $closeList();
            $html[] = '<h2 class="font-display font-bold text-2xl sm:text-[1.65rem] text-slate-950 dark:text-white pt-6 tracking-tight">' . _inline_md(substr($line, 3)) . '</h2>';
        } elseif (str_starts_with($line, '> ')) {
            $flushPara();
            $closeList();
            $html[] = '<blockquote class="border-l-4 border-emerald-500 pl-5 py-1 my-2 italic text-slate-700 dark:text-slate-300 bg-emerald-50/50 dark:bg-emerald-950/30 rounded-r-xl">' . _inline_md(substr($line, 2)) . '</blockquote>';
        } elseif (preg_match('/^[-*]\s+(.+)$/', $line, $m)) {
            $flushPara();
            if (!$inList) {
                $html[] = '<ul class="space-y-2.5 pl-5 list-disc marker:text-emerald-600 dark:marker:text-emerald-400 text-base text-slate-700 dark:text-slate-300 leading-relaxed">';
                $inList = true;
            }
            $html[] = '<li>' . _inline_md($m[1]) . '</li>';
        } else {
            $closeList();
            $para[] = $line;
        }
    }
    $flushPara();
    $closeList();
    return implode("\n", $html);
}

/**
 * Generate interconnected schema.org JSON-LD graph associating iDevMight29K, MPAS,
 * the official Blog, all 3 leadership members, and @idevmight29k social profiles.
 */
function build_jsonld_graph(
    array $eco,
    array $team,
    string $siteKey,
    string $pageUrl,
    string $pageTitle,
    string $pageDesc,
    array $extraNodes = []
): string {
    $hubUrl  = rtrim($eco['sites']['idevmight29k']['url'], '/');
    $blogUrl = rtrim($eco['sites']['idevmight29kblog']['url'], '/');
    $sameAs  = array_values(array_map(fn($s) => $s['url'], $eco['socials'] ?? []));
    foreach (($eco['same_as_cold_socials'] ?? []) as $coldUrl) {
        $sameAs[] = $coldUrl;
    }
    $sameAs[] = $blogUrl;
    $sameAs   = array_values(array_unique($sameAs));

    $memberRefs = [];
    $personNodes = [];
    foreach ($team as $m) {
        $pid = person_schema_id($m);
        $memberRefs[] = ['@id' => $pid];
        $affiliations = [['@id' => $hubUrl . '/#organization']];
        if (!empty($m['university'])) {
            $affiliations[] = [
                '@type'  => 'CollegeOrUniversity',
                'name'   => $m['university'],
                'sameAs' => 'https://www.nust.ac.zw',
            ];
        }
        $personNode = [
            '@type'         => 'Person',
            '@id'           => $pid,
            'name'          => $m['name'],
            'alternateName' => !empty($m['alternate_names']) ? $m['alternate_names'] : $m['alias'],
            'jobTitle'      => !empty($m['job_title_schema']) ? $m['job_title_schema'] : $m['role'],
            'description'   => $m['bio'],
            'url'           => !empty($m['portfolio_url']) ? $m['portfolio_url'] : $m['url'],
            'mainEntityOfPage' => $m['url'],
            'email'         => 'mailto:' . $m['email'],
            'worksFor'      => ['@id' => $hubUrl . '/#organization'],
            'affiliation'   => count($affiliations) === 1 ? $affiliations[0] : $affiliations,
            'knowsAbout'    => $m['focus'],
        ];
        if (!empty($m['club'])) {
            $personNode['memberOf'] = [
                '@type' => 'Organization',
                'name'  => $m['club'],
            ];
        }
        if (!empty($m['same_as'])) {
            $personNode['sameAs'] = array_values(array_unique($m['same_as']));
        }
        $personNodes[] = $personNode;
    }

    $orgNode = [
        '@type'              => 'Organization',
        '@id'                => $hubUrl . '/#organization',
        'name'               => $eco['brand']['name'],
        'description'        => $eco['brand']['subtagline'],
        'url'                => $hubUrl,
        'logo'               => $hubUrl . '/assets/logo.svg',
        'email'              => $eco['brand']['email'],
        'foundingDate'       => (string) $eco['brand']['founded_year'],
        'parentOrganization' => [
            '@type' => 'Organization',
            'name'  => $eco['brand']['parent_org'],
        ],
        'address' => [
            '@type'           => 'PostalAddress',
            'addressLocality' => 'Bulawayo',
            'addressCountry'  => 'ZW',
        ],
        'sameAs' => $sameAs,
        'member' => $memberRefs,
    ];

    $websiteNode = [
        '@type'       => ($siteKey === 'idevmight29kblog') ? 'Blog' : 'WebSite',
        '@id'         => rtrim($eco['sites'][$siteKey]['url'], '/') . '/#website',
        'name'        => $eco['sites'][$siteKey]['title'],
        'description' => $eco['sites'][$siteKey]['description'],
        'url'         => rtrim($eco['sites'][$siteKey]['url'], '/') . '/',
        'publisher'   => ['@id' => $hubUrl . '/#organization'],
        'inLanguage'  => 'en',
    ];

    $graph = array_merge([$orgNode, $websiteNode], $personNodes, $extraNodes);
    return json_encode(
        ['@context' => 'https://schema.org', '@graph' => $graph],
        JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT
    );
}
