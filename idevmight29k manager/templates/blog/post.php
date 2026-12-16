<?php
/**
 * Site #2 — Individual SEO Blog Article Page (idevmight29kblog.vercel.app/posts/<slug>/)
 * Emits full schema.org BlogPosting JSON-LD linked directly to the author's portfolio & iDevMight29K Org.
 */
$siteKey      = 'idevmight29kblog';
$siteCfg      = $eco['sites'][$siteKey];
$hubUrl       = rtrim($eco['sites']['idevmight29k']['url'], '/');
$blogUrl      = rtrim($siteCfg['url'], '/');
$teamMap      = team_by_id($team);
$author       = $teamMap[$currentPost['author']] ?? $team[0];

$pageTitle    = $currentPost['title'] . ' — iDevMight29K Blog';
$pageDesc     = $currentPost['excerpt'];
$canonicalUrl = $blogUrl . '/posts/' . $currentPost['slug'] . '/';
$assetPrefix  = '../../assets';
$ogType       = 'article';

$extraJsonLdNodes = [
    [
        '@type'            => 'BlogPosting',
        '@id'              => $canonicalUrl . '#article',
        'headline'         => $currentPost['title'],
        'description'      => $currentPost['excerpt'],
        'datePublished'    => $currentPost['date'],
        'dateModified'     => $currentPost['date'],
        'articleSection'   => $currentPost['topic'],
        'url'              => $canonicalUrl,
        'mainEntityOfPage' => $canonicalUrl,
        'image'            => $blogUrl . '/assets/og-card.png',
        'author'           => ['@id' => rtrim($author['url'], '/') . '/#person'],
        'publisher'        => ['@id' => $hubUrl . '/#organization'],
        'isPartOf'         => ['@id' => $blogUrl . '/#website'],
    ],
];

$navItems = [
    ['label' => '← All Articles', 'href' => '../../'],
    ['label' => 'Official Hub',   'href' => $hubUrl, 'external' => true],
    ['label' => $author['alias'] . ' Portfolio', 'href' => $author['url'], 'external' => true],
];

require __DIR__ . '/../partials/head.php';
require __DIR__ . '/../partials/navbar.php';
?>

<main id="top" class="flex-1">
  <article class="max-w-3xl mx-auto px-5 sm:px-6 pt-12 pb-18 sm:pt-16 sm:pb-24">
    <!-- Breadcrumb -->
    <nav aria-label="Breadcrumb" class="mb-6 flex items-center gap-2 font-mono-label text-xs text-slate-500 dark:text-slate-400">
      <a href="../../" class="hover:text-emerald-700 dark:hover:text-emerald-400">iDevMight29K Blog</a>
      <span>/</span>
      <span class="text-emerald-700 dark:text-emerald-400"><?= e($currentPost['topic']) ?></span>
    </nav>

    <!-- Article Header -->
    <header class="pb-8 border-b border-slate-200 dark:border-slate-800">
      <div class="flex flex-wrap items-center gap-2.5 text-xs mb-4">
        <span class="px-2.5 py-1 rounded-full font-mono-label text-[10.5px] font-semibold bg-amber-50 text-amber-800 border border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/70">
          <?= e($currentPost['topic']) ?>
        </span>
        <time datetime="<?= e($currentPost['date']) ?>" class="font-mono-label text-slate-500 dark:text-slate-400"><?= e($currentPost['date']) ?></time>
        <span class="text-slate-300 dark:text-slate-700">•</span>
        <span class="font-mono-label text-slate-500 dark:text-slate-400"><?= e($currentPost['read_time']) ?></span>
      </div>

      <h1 class="font-display font-bold text-3xl sm:text-4xl lg:text-[2.65rem] tracking-tight text-slate-950 dark:text-white leading-[1.12]">
        <?= e($currentPost['title']) ?>
      </h1>
      <p class="mt-4 text-base sm:text-lg text-slate-600 dark:text-slate-300 leading-relaxed">
        <?= e($currentPost['excerpt']) ?>
      </p>

      <!-- Author Byline -->
      <div class="mt-6 flex items-center justify-between flex-wrap gap-4">
        <a href="<?= e($author['url']) ?>" target="_blank" rel="noopener" class="group inline-flex items-center gap-3">
          <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-600 to-teal-600 text-white font-display font-bold text-sm flex items-center justify-center">
            <?= e($author['initials']) ?>
          </div>
          <div>
            <div class="text-sm font-semibold text-slate-950 dark:text-white group-hover:text-emerald-700 dark:group-hover:text-emerald-400">
              <?= e($author['name']) ?>
            </div>
            <div class="text-xs text-slate-500 dark:text-slate-400">
              <?= e($author['role']) ?> at iDevMight29K · View Portfolio ↗
            </div>
          </div>
        </a>
      </div>
    </header>

    <!-- Article Body -->
    <div class="mt-9 space-y-5">
      <?= $articleHtml . "\n" ?>
    </div>

    <!-- Author Attribution Card -->
    <aside class="mt-12 rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-5">
      <div class="space-y-1.5">
        <div class="font-mono-label text-[11px] uppercase tracking-wider text-emerald-700 dark:text-emerald-400">About the Author</div>
        <div class="font-display font-bold text-lg text-slate-950 dark:text-white"><?= e($author['name']) ?> — <?= e($author['role']) ?></div>
        <p class="text-sm text-slate-600 dark:text-slate-400 max-w-xl"><?= e($author['bio']) ?></p>
      </div>
      <a href="<?= e($author['url']) ?>" target="_blank" rel="noopener"
         class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl text-xs font-semibold bg-slate-950 text-white hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500 shrink-0 transition-colors">
        <span>Visit Portfolio</span>
        <?= icon_svg('arrow-up-right', 'w-3.5 h-3.5') ?>
      </a>
    </aside>

    <!-- More Dispatches -->
    <section class="mt-14 pt-10 border-t border-slate-200 dark:border-slate-800">
      <div class="flex items-center justify-between mb-6">
        <h2 class="font-display font-bold text-xl text-slate-950 dark:text-white">More from iDevMight29K Blog</h2>
        <a href="../../" class="text-xs font-semibold text-emerald-700 dark:text-emerald-400 hover:underline">All articles →</a>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <?php foreach ($posts as $other): ?>
          <?php if ($other['slug'] === $currentPost['slug']) continue; ?>
          <a href="../<?= e($other['slug']) ?>/"
             class="card-lift group rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 p-5 block">
            <div class="font-mono-label text-[10.5px] text-amber-700 dark:text-amber-400 mb-1.5"><?= e($other['topic']) ?> · <?= e($other['read_time']) ?></div>
            <div class="font-display font-bold text-base text-slate-950 dark:text-white group-hover:text-emerald-700 dark:group-hover:text-emerald-400 leading-snug">
              <?= e($other['title']) ?>
            </div>
          </a>
        <?php endforeach; ?>
      </div>
    </section>
  </article>
</main>

<?php require __DIR__ . '/../partials/footer.php'; ?>

