<?php
/**
 * Site #2 — iDevMight29K Official Blog Index (idevmight29kblog.vercel.app)
 * Uses the exact locked-in Option A Editorial Design System & shared MPAS partials.
 */
$siteKey      = 'idevmight29kblog';
$siteCfg      = $eco['sites'][$siteKey];
$pageTitle    = $siteCfg['title'];
$pageDesc     = $siteCfg['description'];
$canonicalUrl = rtrim($siteCfg['url'], '/') . '/';
$assetPrefix  = './assets';
$hubUrl       = rtrim($eco['sites']['idevmight29k']['url'], '/');
$teamMap      = team_by_id($team);

$topics = array_values(array_unique(array_map(fn($p) => $p['topic'], $posts)));
$featured = $posts[0] ?? null;

$navItems = [
    ['label' => 'Official Hub', 'href' => $hubUrl, 'external' => true],
    ['label' => 'Articles',     'href' => '#articles'],
    ['label' => 'Topics',       'href' => '#topics'],
    ['label' => 'Authors',      'href' => '#authors'],
    ['label' => 'RSS',          'href' => './rss.xml'],
];

require __DIR__ . '/../partials/head.php';
require __DIR__ . '/../partials/navbar.php';
?>

<main id="top" class="flex-1">

  <!-- ══ BLOG HERO ═════════════════════════════════════════════════════════════ -->
  <section class="relative overflow-hidden bg-editorial-grid border-b border-slate-200/80 dark:border-slate-800/80">
    <div aria-hidden="true" class="pointer-events-none absolute -top-24 -right-24 w-96 h-96 rounded-full bg-emerald-400/14 dark:bg-emerald-500/12 blur-3xl animate-soft-float"></div>
    <div aria-hidden="true" class="pointer-events-none absolute -bottom-24 -left-24 w-80 h-80 rounded-full bg-amber-400/14 dark:bg-amber-500/10 blur-3xl animate-soft-float-delayed"></div>

    <div class="relative max-w-6xl mx-auto px-5 sm:px-6 pt-14 pb-14 sm:pt-20 sm:pb-18">
      <div data-reveal class="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full bg-white/90 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 shadow-xs mb-6">
        <span class="relative flex h-2.5 w-2.5">
          <span class="animate-pulse-ring absolute inline-flex h-full w-full rounded-full bg-emerald-500"></span>
          <span class="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-600 dark:bg-emerald-400"></span>
        </span>
        <span class="font-mono-label text-[11px] font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
          Official Publication of <a href="<?= e($hubUrl) ?>" target="_blank" rel="noopener" class="text-emerald-700 dark:text-emerald-400 hover:underline">iDevMight29K</a> · <?= e($eco['brand']['parent_org']) ?>
        </span>
      </div>

      <h1 data-reveal style="--reveal-delay: 50ms" class="font-display font-bold text-4xl sm:text-5xl tracking-tight text-slate-950 dark:text-white leading-[1.08] max-w-3xl">
        The <span class="text-gradient-brand">iDevMight29K</span> Journal
      </h1>
      <p data-reveal style="--reveal-delay: 100ms" class="mt-4 text-base sm:text-lg text-slate-600 dark:text-slate-300 leading-relaxed max-w-2xl">
        Dispatches on AI, networking, mobile engineering, cybersecurity, cyber etiquette, and scaling hackathon builds into lasting local infrastructure. <strong class="text-slate-900 dark:text-white font-semibold">Knowledge is Power.</strong>
      </p>

      <!-- Featured Lead Dispatch -->
      <?php if ($featured): $fAuthor = $teamMap[$featured['author']] ?? null; ?>
        <article data-reveal style="--reveal-delay: 150ms"
                 class="card-lift mt-10 rounded-2xl bg-white dark:bg-slate-900/95 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 dark:hover:border-emerald-500 p-6 sm:p-8 shadow-xs hover:shadow-md">
          <div class="flex flex-wrap items-center gap-2.5 text-xs mb-3">
            <span class="font-mono-label text-[10.5px] font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/70 dark:text-emerald-300 dark:border-emerald-800">
              Featured Dispatch
            </span>
            <span class="px-2.5 py-1 rounded-full font-mono-label text-[10.5px] font-semibold bg-amber-50 text-amber-800 border border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/70">
              <?= e($featured['topic']) ?>
            </span>
            <span class="font-mono-label text-slate-400 dark:text-slate-500"><?= e($featured['date']) ?> · <?= e($featured['read_time']) ?></span>
          </div>

          <h2 class="font-display font-bold text-2xl sm:text-3xl tracking-tight text-slate-950 dark:text-white leading-snug max-w-3xl">
            <a href="./posts/<?= e($featured['slug']) ?>/" class="hover:text-emerald-700 dark:hover:text-emerald-400 transition-colors">
              <?= e($featured['title']) ?>
            </a>
          </h2>
          <p class="mt-3 text-slate-600 dark:text-slate-300 leading-relaxed max-w-3xl">
            <?= e($featured['excerpt']) ?>
          </p>

          <div class="mt-6 pt-4 border-t border-slate-100 dark:border-slate-800 flex flex-wrap items-center justify-between gap-4">
            <?php if ($fAuthor): ?>
              <a href="<?= e($fAuthor['url']) ?>" target="_blank" rel="noopener" class="inline-flex items-center gap-2.5 group">
                <span class="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-600 to-teal-600 text-white font-display font-bold text-xs flex items-center justify-center">
                  <?= e($fAuthor['initials']) ?>
                </span>
                <span class="text-sm font-medium text-slate-800 dark:text-slate-200 group-hover:text-emerald-700 dark:group-hover:text-emerald-400">
                  <?= e($fAuthor['name']) ?> <span class="text-slate-400 dark:text-slate-500 font-normal">· <?= e($fAuthor['role']) ?></span>
                </span>
              </a>
            <?php endif; ?>
            <a href="./posts/<?= e($featured['slug']) ?>/"
               class="group inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-semibold bg-slate-950 text-white hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500 transition-colors">
              <span>Read Article</span>
              <?= icon_svg('arrow-right', 'w-4 h-4 transition-transform duration-200 group-hover:translate-x-1') ?>
            </a>
          </div>
        </article>
      <?php endif; ?>
    </div>
  </section>

  <!-- ══ ALL ARTICLES + TOPIC FILTER PILLS ═════════════════════════════════════ -->
  <section id="articles" class="py-16 sm:py-22">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div id="topics" data-reveal class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-9">
        <div>
          <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-emerald-700 dark:text-emerald-400 mb-1">
            All Dispatches
          </div>
          <h2 class="font-display font-bold text-2xl sm:text-3xl tracking-tight text-slate-950 dark:text-white">
            Browse by focus area
          </h2>
        </div>

        <div class="flex flex-wrap gap-2" role="group" aria-label="Filter articles by topic">
          <button type="button" data-topic-filter="all" aria-pressed="true"
                  class="px-3.5 py-1.5 rounded-full text-xs font-semibold border border-slate-300 dark:border-slate-700 bg-slate-950 text-white dark:bg-emerald-600 transition-colors cursor-pointer">
            All (<?= count($posts) ?>)
          </button>
          <?php foreach ($topics as $tp): ?>
            <button type="button" data-topic-filter="<?= e($tp) ?>" aria-pressed="false"
                    class="px-3.5 py-1.5 rounded-full text-xs font-semibold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-300 hover:border-emerald-400 transition-colors cursor-pointer">
              <?= e($tp) ?>
            </button>
          <?php endforeach; ?>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
        <?php foreach ($posts as $idx => $post): $author = $teamMap[$post['author']] ?? null; ?>
          <article data-reveal data-post-topic="<?= e($post['topic']) ?>" style="--reveal-delay: <?= $idx * 65 ?>ms"
                   class="card-lift group rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 dark:hover:border-emerald-500 p-6 flex flex-col justify-between shadow-xs hover:shadow-md">
            <div>
              <div class="flex items-center justify-between gap-2 text-xs mb-3">
                <span class="px-2.5 py-0.5 rounded-full font-mono-label text-[10.5px] font-semibold bg-amber-50 text-amber-800 border border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/70">
                  <?= e($post['topic']) ?>
                </span>
                <span class="font-mono-label text-slate-400 dark:text-slate-500"><?= e($post['read_time']) ?></span>
              </div>
              <h3 class="font-display font-bold text-lg text-slate-950 dark:text-white leading-snug group-hover:text-emerald-700 dark:group-hover:text-emerald-400 transition-colors">
                <a href="./posts/<?= e($post['slug']) ?>/"><?= e($post['title']) ?></a>
              </h3>
              <p class="mt-2.5 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                <?= e($post['excerpt']) ?>
              </p>
            </div>

            <div class="mt-6 pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
              <?php if ($author): ?>
                <a href="<?= e($author['url']) ?>" target="_blank" rel="noopener" class="font-medium text-slate-700 dark:text-slate-300 hover:text-emerald-700 dark:hover:text-emerald-400">
                  <?= e($author['name']) ?>
                </a>
              <?php endif; ?>
              <a href="./posts/<?= e($post['slug']) ?>/" class="inline-flex items-center gap-1 font-semibold text-emerald-700 dark:text-emerald-400">
                <span>Read</span>
                <?= icon_svg('arrow-right', 'w-3.5 h-3.5 transition-transform duration-200 group-hover:translate-x-0.5') ?>
              </a>
            </div>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <!-- ══ AUTHORS / CONTRIBUTORS STRIP ══════════════════════════════════════════ -->
  <section id="authors" class="py-16 sm:py-20 bg-white dark:bg-[#0B1220] border-t border-slate-200/80 dark:border-slate-800/80">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
        <div>
          <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-emerald-700 dark:text-emerald-400 mb-1">
            Editorial Contributors
          </div>
          <h2 class="font-display font-bold text-2xl sm:text-3xl tracking-tight text-slate-950 dark:text-white">
            Written by the iDevMight29K Leadership
          </h2>
        </div>
        <a href="<?= e($hubUrl) ?>" target="_blank" rel="noopener" class="inline-flex items-center gap-1 text-sm font-semibold text-emerald-700 dark:text-emerald-400">
          <span>About iDevMight29K</span>
          <?= icon_svg('arrow-up-right', 'w-4 h-4') ?>
        </a>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <?php foreach ($team as $idx => $m): ?>
          <a href="<?= e($m['url']) ?>" target="_blank" rel="noopener" data-reveal style="--reveal-delay: <?= $idx * 60 ?>ms"
             class="card-lift group rounded-2xl bg-[#FAFBF9] dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 dark:hover:border-emerald-500 p-5 flex items-center justify-between gap-4">
            <div class="flex items-center gap-3.5 min-w-0">
              <div class="w-11 h-11 rounded-xl bg-slate-900 dark:bg-emerald-950 text-white dark:text-emerald-300 border border-slate-800 dark:border-emerald-800 font-display font-bold text-sm flex items-center justify-center shrink-0">
                <?= e($m['initials']) ?>
              </div>
              <div class="min-w-0">
                <div class="font-display font-bold text-base text-slate-950 dark:text-white truncate group-hover:text-emerald-700 dark:group-hover:text-emerald-400"><?= e($m['name']) ?></div>
                <div class="text-xs text-slate-500 dark:text-slate-400 truncate"><?= e($m['role']) ?> · <?= e($m['subtitle']) ?></div>
              </div>
            </div>
            <?= icon_svg('arrow-up-right', 'w-4 h-4 text-slate-400 group-hover:text-emerald-600 shrink-0') ?>
          </a>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

</main>

<?php require __DIR__ . '/../partials/footer.php'; ?>

