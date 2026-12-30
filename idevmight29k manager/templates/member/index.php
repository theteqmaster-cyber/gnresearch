<?php
/**
 * Sites #3, #4, #5 — Unified Leadership Portfolio Template (mphathisi / siya / vongai)
 * Inherits the exact Option A Light Editorial + Dark Toggle design system and links
 * bidirectionally with iDevMight29K Hub, Blog, and fellow leadership profiles.
 *
 * Expected variable: $member (row from data/team.json)
 */
$siteKey      = $member['site_key'];
$siteCfg      = $eco['sites'][$siteKey];
$pageTitle    = $siteCfg['title'];
$pageDesc     = $siteCfg['description'];
$canonicalUrl = rtrim($siteCfg['url'], '/') . '/';
$assetPrefix  = './assets';
$hubUrl       = rtrim($eco['sites']['idevmight29k']['url'], '/');
$blogUrl      = rtrim($eco['sites']['idevmight29kblog']['url'], '/');

$memberProjects = array_values(array_filter(
    $projects,
    fn($p) => in_array($member['id'], $p['contributors'], true)
));
$memberPosts = array_values(array_filter(
    $posts,
    fn($p) => $p['author'] === $member['id']
));
$fellowTeam = array_values(array_filter(
    $team,
    fn($m) => $m['id'] !== $member['id']
));

$accentMap = [
    'emerald' => ['grad' => 'from-emerald-600 to-teal-600 ring-emerald-500/20', 'badge' => 'text-emerald-700 dark:text-emerald-400'],
    'amber'   => ['grad' => 'from-amber-500 to-orange-600 ring-amber-500/20',   'badge' => 'text-amber-700 dark:text-amber-400'],
    'teal'    => ['grad' => 'from-teal-600 to-cyan-600 ring-teal-500/20',       'badge' => 'text-teal-700 dark:text-teal-400'],
];
$acc = $accentMap[$member['accent']] ?? $accentMap['emerald'];

$extraJsonLdNodes = [
    [
        '@type'      => 'ProfilePage',
        '@id'        => $canonicalUrl . '#profilepage',
        'url'        => $canonicalUrl,
        'name'       => $pageTitle,
        'mainEntity' => ['@id' => person_schema_id($member)],
        'isPartOf'   => ['@id' => $hubUrl . '/#organization'],
    ],
];

$navItems = [
    ['label' => '← iDevMight29K', 'href' => $hubUrl, 'external' => true],
    ['label' => 'Focus',          'href' => '#pillars'],
    ['label' => 'Projects',       'href' => '#projects'],
    ['label' => 'Writing',        'href' => '#writing'],
    ['label' => 'Team',           'href' => '#fellows'],
];

require __DIR__ . '/../partials/head.php';
require __DIR__ . '/../partials/navbar.php';
?>

<main id="top" class="flex-1">

  <!-- ══ MEMBER HERO ═══════════════════════════════════════════════════════════ -->
  <section class="relative overflow-hidden bg-editorial-grid border-b border-slate-200/80 dark:border-slate-800/80">
    <div aria-hidden="true" class="pointer-events-none absolute -top-24 -right-24 w-96 h-96 rounded-full bg-emerald-400/14 dark:bg-emerald-500/12 blur-3xl animate-soft-float"></div>
    <div aria-hidden="true" class="pointer-events-none absolute -bottom-24 -left-24 w-80 h-80 rounded-full bg-amber-400/14 dark:bg-amber-500/10 blur-3xl animate-soft-float-delayed"></div>

    <div class="relative max-w-6xl mx-auto px-5 sm:px-6 pt-14 pb-16 sm:pt-20 sm:pb-20">
      <!-- Foundation Affiliation Badge -->
      <div data-reveal class="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full bg-white/90 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 shadow-xs mb-7">
        <span class="relative flex h-2.5 w-2.5">
          <span class="animate-pulse-ring absolute inline-flex h-full w-full rounded-full bg-emerald-500"></span>
          <span class="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-600 dark:bg-emerald-400"></span>
        </span>
        <span class="font-mono-label text-[11px] font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
          <?= e($member['role']) ?> · <a href="<?= e($hubUrl) ?>" target="_blank" rel="noopener" class="text-emerald-700 dark:text-emerald-400 hover:underline">iDevMight29K (<?= e($eco['brand']['parent_org']) ?>)</a>
        </span>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        <div class="lg:col-span-8">
          <div data-reveal style="--reveal-delay: 50ms" class="flex items-center gap-4 mb-5">
            <div class="w-16 h-16 sm:w-18 sm:h-18 rounded-2xl bg-gradient-to-br <?= $acc['grad'] ?> ring-4 text-white font-display font-bold text-2xl flex items-center justify-center shrink-0 shadow-sm">
              <?= e($member['initials']) ?>
            </div>
            <div>
              <h1 class="font-display font-bold text-3xl sm:text-5xl tracking-tight text-slate-950 dark:text-white leading-none">
                <?= e($member['name']) ?>
              </h1>
              <div class="mt-2 flex flex-wrap items-center gap-2 text-sm">
                <span class="font-semibold <?= $acc['badge'] ?>"><?= e($member['role']) ?></span>
                <span class="text-slate-300 dark:text-slate-600">•</span>
                <span class="font-mono-label text-xs text-slate-500 dark:text-slate-400"><?= e($member['subtitle']) ?></span>
              </div>
            </div>
          </div>

          <p data-reveal style="--reveal-delay: 100ms" class="font-display font-semibold text-xl sm:text-2xl text-slate-800 dark:text-slate-100 leading-snug max-w-2xl">
            <?= e($member['headline']) ?>
          </p>
          <p data-reveal style="--reveal-delay: 140ms" class="mt-4 text-base text-slate-600 dark:text-slate-300 leading-relaxed max-w-2xl">
            <?= e($member['bio']) ?>
          </p>

          <div data-reveal style="--reveal-delay: 180ms" class="mt-7 flex flex-wrap items-center gap-3">
            <a href="mailto:<?= e($member['email']) ?>"
               class="group inline-flex items-center gap-2 px-5 py-3 rounded-xl text-sm font-semibold bg-slate-950 text-white hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500 transition-all shadow-sm">
              <?= icon_svg('mail', 'w-4 h-4') ?>
              <span>Connect</span>
            </a>
            <?php if (!empty($member['portfolio_url'])): ?>
            <a href="<?= e($member['portfolio_url']) ?>" target="_blank" rel="me noopener"
               class="inline-flex items-center gap-1.5 px-5 py-3 rounded-xl text-sm font-semibold bg-white dark:bg-slate-900 text-slate-800 dark:text-slate-100 border border-slate-300 dark:border-slate-700 hover:border-emerald-500 transition-all">
              <span>mphathisi.com</span>
              <?= icon_svg('arrow-up-right', 'w-4 h-4') ?>
            </a>
            <?php endif; ?>
            <?php if (!empty($member['github_url'])): ?>
            <a href="<?= e($member['github_url']) ?>" target="_blank" rel="me noopener"
               class="inline-flex items-center gap-1.5 px-5 py-3 rounded-xl text-sm font-semibold bg-white dark:bg-slate-900 text-slate-800 dark:text-slate-100 border border-slate-300 dark:border-slate-700 hover:border-emerald-500 transition-all">
              <span>GitHub</span>
              <?= icon_svg('arrow-up-right', 'w-4 h-4') ?>
            </a>
            <?php endif; ?>
            <?php if (!empty($member['linkedin_url'])): ?>
            <a href="<?= e($member['linkedin_url']) ?>" target="_blank" rel="me noopener"
               class="inline-flex items-center gap-1.5 px-5 py-3 rounded-xl text-sm font-semibold bg-white dark:bg-slate-900 text-slate-800 dark:text-slate-100 border border-slate-300 dark:border-slate-700 hover:border-emerald-500 transition-all">
              <span>LinkedIn</span>
              <?= icon_svg('arrow-up-right', 'w-4 h-4') ?>
            </a>
            <?php endif; ?>
            <a href="<?= e($hubUrl) ?>" target="_blank" rel="noopener"
               class="inline-flex items-center gap-1.5 px-4 py-3 rounded-xl text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-emerald-700 dark:hover:text-emerald-400 transition-colors">
              <span>iDevMight29K Hub ↗</span>
            </a>
            <a href="<?= e($blogUrl) ?>" target="_blank" rel="noopener"
               class="inline-flex items-center gap-1.5 px-4 py-3 rounded-xl text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-emerald-700 dark:hover:text-emerald-400 transition-colors">
              <span>Read Blog ↗</span>
            </a>
          </div>
        </div>

        <!-- Focus Domains Card -->
        <div data-reveal style="--reveal-delay: 200ms" class="lg:col-span-4 rounded-2xl bg-white/95 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 p-6 shadow-xs space-y-4">
          <div class="font-mono-label text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Core Focus Domains
          </div>
          <div class="flex flex-wrap gap-2">
            <?php foreach ($member['focus'] as $f): ?>
              <span class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-[#FAFBF9] dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200">
                <?= e($f) ?>
              </span>
            <?php endforeach; ?>
          </div>
          <div class="pt-4 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-500 dark:text-slate-400 space-y-1">
            <div><strong class="text-slate-800 dark:text-slate-200">Foundation:</strong> iDevMight29K (under <?= e($eco['brand']['parent_org']) ?>)</div>
            <?php if (!empty($member['university'])): ?>
            <div><strong class="text-slate-800 dark:text-slate-200">Education:</strong> BSc Computer Science · NUST Bulawayo</div>
            <?php endif; ?>
            <?php if (!empty($member['club'])): ?>
            <div><strong class="text-slate-800 dark:text-slate-200">Community:</strong> <?= e($member['club']) ?></div>
            <?php endif; ?>
            <div><strong class="text-slate-800 dark:text-slate-200">Base:</strong> <?= e($eco['brand']['location']) ?></div>
            <div><strong class="text-slate-800 dark:text-slate-200">Handle:</strong> <?= e($eco['brand']['handle']) ?></div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- ══ ROLE PILLARS ══════════════════════════════════════════════════════════ -->
  <section id="pillars" class="py-16 sm:py-22">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="mb-9">
        <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-emerald-700 dark:text-emerald-400 mb-2">
          01 // Leadership Mandate
        </div>
        <h2 class="font-display font-bold text-2xl sm:text-3xl tracking-tight text-slate-950 dark:text-white">
          What <?= e($member['alias']) ?> leads at iDevMight29K
        </h2>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
        <?php foreach ($member['pillars'] as $idx => $pil): ?>
          <article data-reveal style="--reveal-delay: <?= $idx * 65 ?>ms"
                   class="card-lift rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 dark:hover:border-emerald-500 p-6 shadow-xs">
            <div class="font-mono-label text-xs font-semibold text-emerald-700 dark:text-emerald-400 mb-3"><?= e($pil['tag']) ?></div>
            <h3 class="font-display font-bold text-lg text-slate-950 dark:text-white"><?= e($pil['title']) ?></h3>
            <p class="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed"><?= e($pil['summary']) ?></p>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <!-- ══ PROJECTS CONTRIBUTED TO ═══════════════════════════════════════════════ -->
  <section id="projects" class="py-16 sm:py-22 bg-white dark:bg-[#0B1220] border-y border-slate-200/80 dark:border-slate-800/80">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-9">
        <div>
          <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-amber-600 dark:text-amber-400 mb-2">
            02 // Builds &amp; Initiatives
          </div>
          <h2 class="font-display font-bold text-2xl sm:text-3xl tracking-tight text-slate-950 dark:text-white">
            Projects with iDevMight29K
          </h2>
        </div>
        <a href="<?= e($hubUrl) ?>/#projects" target="_blank" rel="noopener" class="inline-flex items-center gap-1 text-sm font-semibold text-emerald-700 dark:text-emerald-400">
          <span>View all on Hub</span>
          <?= icon_svg('arrow-up-right', 'w-4 h-4') ?>
        </a>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
        <?php foreach ($memberProjects as $idx => $proj): ?>
          <article data-reveal style="--reveal-delay: <?= $idx * 65 ?>ms"
                   class="card-lift rounded-2xl bg-[#FAFBF9] dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 dark:hover:border-emerald-500 p-6 flex flex-col justify-between">
            <div>
              <div class="flex items-center justify-between gap-2 mb-3">
                <span class="px-2.5 py-0.5 rounded-full font-mono-label text-[10.5px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/70 dark:text-emerald-300 dark:border-emerald-800">
                  <?= e($proj['status']) ?>
                </span>
                <span class="font-mono-label text-[11px] text-slate-400"><?= e($proj['year']) ?></span>
              </div>
              <h3 class="font-display font-bold text-xl text-slate-950 dark:text-white">
                <?php if (!empty($proj['url'])): ?>
                  <a href="<?= e($proj['url']) ?>" target="_blank" rel="noopener" class="hover:text-emerald-700 dark:hover:text-emerald-400 inline-flex items-center gap-1.5 transition-colors">
                    <span><?= e($proj['name']) ?></span>
                    <?= icon_svg('arrow-up-right', 'w-4 h-4 opacity-60') ?>
                  </a>
                <?php else: ?>
                  <?= e($proj['name']) ?>
                <?php endif; ?>
              </h3>
              <div class="text-xs font-medium text-amber-700 dark:text-amber-400 mt-0.5"><?= e($proj['category']) ?></div>
              <p class="mt-3 text-sm text-slate-600 dark:text-slate-300 leading-relaxed"><?= e($proj['summary']) ?></p>
            </div>
            <div class="mt-5 pt-4 border-t border-slate-200/70 dark:border-slate-800 flex flex-wrap gap-1.5">
              <?php foreach ($proj['tags'] as $t): ?>
                <span class="px-2 py-0.5 rounded-md text-[11px] font-medium bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300">
                  <?= e($t) ?>
                </span>
              <?php endforeach; ?>
            </div>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <!-- ══ PUBLISHED WRITING ON iDevMight29K BLOG ════════════════════════════════ -->
  <section id="writing" class="py-16 sm:py-22">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-9">
        <div>
          <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-emerald-700 dark:text-emerald-400 mb-2">
            03 // Published Writing
          </div>
          <h2 class="font-display font-bold text-2xl sm:text-3xl tracking-tight text-slate-950 dark:text-white">
            Articles on iDevMight29K Blog
          </h2>
        </div>
        <a href="<?= e($blogUrl) ?>" target="_blank" rel="noopener" class="inline-flex items-center gap-1 text-sm font-semibold text-emerald-700 dark:text-emerald-400">
          <span>All Blog Dispatches</span>
          <?= icon_svg('arrow-up-right', 'w-4 h-4') ?>
        </a>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
        <?php foreach ($memberPosts as $post): ?>
          <article data-reveal class="card-lift group rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 p-6 shadow-xs">
            <div class="flex items-center justify-between text-xs mb-3">
              <span class="px-2.5 py-0.5 rounded-full font-mono-label text-[10.5px] font-semibold bg-amber-50 text-amber-800 border border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/70">
                <?= e($post['topic']) ?>
              </span>
              <span class="font-mono-label text-slate-400"><?= e($post['date']) ?> · <?= e($post['read_time']) ?></span>
            </div>
            <h3 class="font-display font-bold text-xl text-slate-950 dark:text-white group-hover:text-emerald-700 dark:group-hover:text-emerald-400 transition-colors">
              <a href="<?= e($blogUrl) ?>/posts/<?= e($post['slug']) ?>/" target="_blank" rel="noopener">
                <?= e($post['title']) ?>
              </a>
            </h3>
            <p class="mt-2.5 text-sm text-slate-600 dark:text-slate-400 leading-relaxed"><?= e($post['excerpt']) ?></p>
            <div class="mt-4">
              <a href="<?= e($blogUrl) ?>/posts/<?= e($post['slug']) ?>/" target="_blank" rel="noopener"
                 class="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 dark:text-emerald-400">
                <span>Read on iDevMight29K Blog</span>
                <?= icon_svg('arrow-up-right', 'w-3.5 h-3.5') ?>
              </a>
            </div>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <!-- ══ FELLOW LEADERSHIP (BIDIRECTIONAL GRAPH) ═══════════════════════════════ -->
  <section id="fellows" class="pb-18 sm:pb-22">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 p-6 sm:p-8">
        <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-slate-500 dark:text-slate-400 mb-4">
          Co-Leading iDevMight29K Together
        </div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <?php foreach ($fellowTeam as $fm): ?>
            <a href="<?= e($fm['url']) ?>" target="_blank" rel="noopener"
               class="card-lift group rounded-xl bg-[#FAFBF9] dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 p-4 flex items-center justify-between gap-4">
              <div class="flex items-center gap-3 min-w-0">
                <div class="w-10 h-10 rounded-xl bg-slate-900 dark:bg-emerald-950 text-white dark:text-emerald-300 font-display font-bold text-xs flex items-center justify-center shrink-0">
                  <?= e($fm['initials']) ?>
                </div>
                <div class="min-w-0">
                  <div class="font-display font-bold text-sm text-slate-950 dark:text-white group-hover:text-emerald-700 dark:group-hover:text-emerald-400 truncate"><?= e($fm['name']) ?></div>
                  <div class="text-xs text-slate-500 dark:text-slate-400 truncate"><?= e($fm['role']) ?> · <?= e($fm['subtitle']) ?></div>
                </div>
              </div>
              <?= icon_svg('arrow-up-right', 'w-4 h-4 text-slate-400 group-hover:text-emerald-600 shrink-0') ?>
            </a>
          <?php endforeach; ?>
        </div>
      </div>
    </div>
  </section>

</main>

<?php require __DIR__ . '/../partials/footer.php'; ?>

