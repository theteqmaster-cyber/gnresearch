<?php
/**
 * Site #1 — iDevMight29K Official Foundation Hub (idevmight29k.vercel.app)
 * Master design template establishing the shared editorial visual language for all 5 sites.
 */
$siteKey      = 'idevmight29k';
$siteCfg      = $eco['sites'][$siteKey];
$pageTitle    = $siteCfg['title'];
$pageDesc     = $siteCfg['description'];
$canonicalUrl = rtrim($siteCfg['url'], '/') . '/';
$assetPrefix  = './assets';
$blogUrl      = rtrim($eco['sites']['idevmight29kblog']['url'], '/');
$teamMap      = team_by_id($team);

$navItems = [
    ['label' => 'Mission',     'href' => '#mission'],
    ['label' => 'Focus Areas', 'href' => '#focus'],
    ['label' => 'Projects',    'href' => '#projects'],
    ['label' => 'Innovators',  'href' => '#team'],
    ['label' => 'Journal',     'href' => '#journal'],
    ['label' => 'Connect',     'href' => '#connect'],
];

require __DIR__ . '/../partials/head.php';
require __DIR__ . '/../partials/navbar.php';
?>

<main id="top" class="flex-1">

  <!-- ══ 1. HERO SECTION ═══════════════════════════════════════════════════════ -->
  <section class="relative overflow-hidden bg-editorial-grid border-b border-slate-200/80 dark:border-slate-800/80">
    <!-- Subtle breathing ambient auras (light animation, zero heaviness) -->
    <div aria-hidden="true" class="pointer-events-none absolute -top-24 -right-24 w-96 h-96 rounded-full bg-emerald-400/15 dark:bg-emerald-500/12 blur-3xl animate-soft-float"></div>
    <div aria-hidden="true" class="pointer-events-none absolute -bottom-28 -left-24 w-80 h-80 rounded-full bg-amber-400/15 dark:bg-amber-500/10 blur-3xl animate-soft-float-delayed"></div>

    <div class="relative max-w-6xl mx-auto px-5 sm:px-6 pt-16 pb-16 sm:pt-24 sm:pb-22">
      <!-- Live Foundation Pill -->
      <div data-reveal class="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full bg-white/90 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 shadow-xs mb-7">
        <span class="relative flex h-2.5 w-2.5">
          <span class="animate-pulse-ring absolute inline-flex h-full w-full rounded-full bg-emerald-500"></span>
          <span class="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-600 dark:bg-emerald-400"></span>
        </span>
        <span class="font-mono-label text-[11px] font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
          Innovation Foundation under <span class="text-emerald-700 dark:text-emerald-400"><?= e($eco['brand']['parent_org']) ?></span> · <?= e($eco['brand']['location']) ?>
        </span>
      </div>

      <!-- Manifesto Headline -->
      <h1 data-reveal style="--reveal-delay: 60ms" class="font-display font-bold text-4xl sm:text-5xl lg:text-[3.75rem] tracking-tight text-slate-950 dark:text-white leading-[1.08] max-w-4xl">
        Architecting <span class="text-gradient-brand">mighty things</span> for the local context — and beyond.
      </h1>

      <p data-reveal style="--reveal-delay: 120ms" class="mt-6 text-base sm:text-lg text-slate-600 dark:text-slate-300 leading-relaxed max-w-2xl">
        <?= e($eco['brand']['subtagline']) ?>
      </p>

      <!-- Primary Actions -->
      <div data-reveal style="--reveal-delay: 170ms" class="mt-8 flex flex-wrap items-center gap-3">
        <a href="#projects"
           class="group inline-flex items-center gap-2 px-5 py-3 rounded-xl text-sm font-semibold bg-slate-950 text-white hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500 transition-all shadow-sm hover:shadow-md">
          <span>Explore Our Builds</span>
          <?= icon_svg('arrow-right', 'w-4 h-4 transition-transform duration-200 group-hover:translate-x-1') ?>
        </a>
        <a href="<?= e($blogUrl) ?>" target="_blank" rel="noopener"
           class="group inline-flex items-center gap-2 px-5 py-3 rounded-xl text-sm font-semibold bg-white dark:bg-slate-900 text-slate-800 dark:text-slate-100 border border-slate-300 dark:border-slate-700 hover:border-emerald-500 dark:hover:border-emerald-400 hover:text-emerald-800 dark:hover:text-emerald-300 transition-all">
          <span>Visit iDevMight29K Blog</span>
          <?= icon_svg('arrow-up-right', 'w-4 h-4 transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5') ?>
        </a>
        <a href="#team"
           class="inline-flex items-center gap-1.5 px-4 py-3 rounded-xl text-sm font-medium text-slate-600 dark:text-slate-400 hover:text-slate-950 dark:hover:text-white transition-colors">
          Meet the Innovators
        </a>
      </div>

      <!-- Crisp Grounded Identity Strip -->
      <div data-reveal style="--reveal-delay: 220ms" class="mt-14 grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <div class="rounded-xl bg-white/90 dark:bg-slate-900/80 border border-slate-200/90 dark:border-slate-800 p-4 backdrop-blur-xs">
          <div class="font-mono-label text-[10.5px] uppercase tracking-wider text-slate-500 dark:text-slate-400">Umbrella</div>
          <div class="font-display font-bold text-lg text-slate-900 dark:text-white mt-1">MPAS Foundation</div>
          <div class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Architecture &amp; Innovation</div>
        </div>
        <div class="rounded-xl bg-white/90 dark:bg-slate-900/80 border border-slate-200/90 dark:border-slate-800 p-4 backdrop-blur-xs">
          <div class="font-mono-label text-[10.5px] uppercase tracking-wider text-slate-500 dark:text-slate-400">Digital Trail</div>
          <div class="font-display font-bold text-lg text-slate-900 dark:text-white mt-1">5 Connected Sites</div>
          <div class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Hub · Blog · 3 Portfolios</div>
        </div>
        <div class="rounded-xl bg-white/90 dark:bg-slate-900/80 border border-slate-200/90 dark:border-slate-800 p-4 backdrop-blur-xs">
          <div class="font-mono-label text-[10.5px] uppercase tracking-wider text-slate-500 dark:text-slate-400">Disciplines</div>
          <div class="font-display font-bold text-lg text-slate-900 dark:text-white mt-1">8 Focus Domains</div>
          <div class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">AI · Security · Tech for All</div>
        </div>
        <div class="rounded-xl bg-white/90 dark:bg-slate-900/80 border border-slate-200/90 dark:border-slate-800 p-4 backdrop-blur-xs">
          <div class="font-mono-label text-[10.5px] uppercase tracking-wider text-slate-500 dark:text-slate-400">Core Ethos</div>
          <div class="font-display font-bold text-lg text-emerald-700 dark:text-emerald-400 mt-1">Knowledge is Power</div>
          <div class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Community &amp; Revenue Scale</div>
        </div>
      </div>
    </div>
  </section>

  <!-- ══ 2. MISSION & MANIFESTO ════════════════════════════════════════════════ -->
  <section id="mission" class="py-18 sm:py-24">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-start">
        <div data-reveal class="lg:col-span-5 space-y-4">
          <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-emerald-700 dark:text-emerald-400">
            01 // Why iDevMight29K Exists
          </div>
          <h2 class="font-display font-bold text-3xl sm:text-4xl tracking-tight text-slate-950 dark:text-white leading-tight">
            Overcoming walls. Stepping into big roles.
          </h2>
          <p class="text-slate-600 dark:text-slate-300 leading-relaxed">
            Too many sharp ideas born in campus labs and weekend hackathons stop the moment presentations end. <strong class="text-slate-900 dark:text-white font-semibold">iDevMight29K</strong> exists to break that cycle — building a visible, verifiable engineering trail that grows our community, wins hackathons, and scales into real revenue-generating infrastructure.
          </p>
          <p class="text-sm text-slate-500 dark:text-slate-400 leading-relaxed">
            Operating under <strong class="text-slate-700 dark:text-slate-200">MPAS</strong>, we design lightweight, high-reliability software tailored to real local realities — constrained bandwidth, everyday hardware, and urgent community needs — while staying sharp enough to compete globally.
          </p>
        </div>

        <div class="lg:col-span-7 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <article data-reveal style="--reveal-delay: 60ms" class="card-lift rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-400/80 dark:hover:border-emerald-600/80 p-5 shadow-xs hover:shadow-md">
            <div class="font-mono-label text-xs font-semibold text-emerald-700 dark:text-emerald-400 mb-3">01 · LOCAL CONTEXT</div>
            <h3 class="font-display font-bold text-base text-slate-900 dark:text-white">Built for Real Constraints</h3>
            <p class="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Fast, low-overhead architectures that run cleanly on real networks and everyday devices — never bloated demos.
            </p>
          </article>

          <article data-reveal style="--reveal-delay: 120ms" class="card-lift rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-amber-400/80 dark:hover:border-amber-500/80 p-5 shadow-xs hover:shadow-md">
            <div class="font-mono-label text-xs font-semibold text-amber-600 dark:text-amber-400 mb-3">02 · DIGITAL TRAIL</div>
            <h3 class="font-display font-bold text-base text-slate-900 dark:text-white">Documented &amp; Discoverable</h3>
            <p class="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Every hackathon sprint, prototype, and research note is published publicly across our hub, blog, and team profiles.
            </p>
          </article>

          <article data-reveal style="--reveal-delay: 180ms" class="card-lift rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-teal-400/80 dark:hover:border-teal-500/80 p-5 shadow-xs hover:shadow-md">
            <div class="font-mono-label text-xs font-semibold text-teal-700 dark:text-teal-400 mb-3">03 · SUSTAINABLE SCALE</div>
            <h3 class="font-display font-bold text-base text-slate-900 dark:text-white">Community Meets Revenue</h3>
            <p class="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Innovations that serve the community deserve recognition and sustainability — turning passion into funded impact.
            </p>
          </article>
        </div>
      </div>
    </div>
  </section>

  <!-- ══ 3. 8 FOCUS AREAS BENTO GRID ═══════════════════════════════════════════ -->
  <section id="focus" class="py-18 sm:py-22 bg-white dark:bg-[#0B1220] border-y border-slate-200/80 dark:border-slate-800/80">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
        <div>
          <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-emerald-700 dark:text-emerald-400 mb-2">
            02 // Core Focus Areas
          </div>
          <h2 class="font-display font-bold text-3xl sm:text-4xl tracking-tight text-slate-950 dark:text-white">
            Where we research, build &amp; educate
          </h2>
        </div>
        <p class="text-sm text-slate-600 dark:text-slate-400 max-w-sm">
          Eight interconnected pillars guiding our engineering builds, community workshops, and technical articles.
        </p>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <?php foreach ($focusAreas as $i => $area): ?>
          <article data-reveal style="--reveal-delay: <?= ($i % 4) * 55 ?>ms"
                   class="card-lift group rounded-2xl bg-[#FAFBF9] dark:bg-slate-900/90 border border-slate-200/90 dark:border-slate-800 hover:border-emerald-400 dark:hover:border-emerald-600 p-5 flex flex-col justify-between">
            <div>
              <div class="flex items-center justify-between mb-4">
                <div class="w-10 h-10 rounded-xl bg-emerald-50 dark:bg-emerald-950/70 border border-emerald-200/80 dark:border-emerald-800/70 text-emerald-700 dark:text-emerald-400 flex items-center justify-center transition-transform duration-200 group-hover:scale-105">
                  <?= icon_svg($area['icon'], 'w-5 h-5') ?>
                </div>
                <span class="font-mono-label text-[10px] font-semibold px-2 py-0.5 rounded-md bg-slate-200/70 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
                  <?= e($area['tag']) ?>
                </span>
              </div>
              <h3 class="font-display font-bold text-base text-slate-900 dark:text-white group-hover:text-emerald-700 dark:group-hover:text-emerald-300 transition-colors">
                <?= e($area['title']) ?>
              </h3>
              <p class="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                <?= e($area['summary']) ?>
              </p>
            </div>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <!-- ══ 4. SHIPPED PROJECTS & HACKATHON TRAIL ═════════════════════════════════ -->
  <section id="projects" class="py-18 sm:py-24">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
        <div>
          <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-amber-600 dark:text-amber-400 mb-2">
            03 // Active Builds &amp; Initiatives
          </div>
          <h2 class="font-display font-bold text-3xl sm:text-4xl tracking-tight text-slate-950 dark:text-white">
            Ideas turned into working systems
          </h2>
        </div>
        <span class="font-mono-label text-xs text-slate-500 dark:text-slate-400">
          Continuously updated as new hackathons &amp; builds ship
        </span>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
        <?php foreach ($projects as $idx => $proj): ?>
          <article data-reveal style="--reveal-delay: <?= $idx * 70 ?>ms"
                   class="card-lift group rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-500/80 dark:hover:border-emerald-500/80 p-6 flex flex-col justify-between shadow-xs hover:shadow-md">
            <div>
              <div class="flex items-center justify-between gap-2 mb-4">
                <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-mono-label font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/70 dark:text-emerald-300 dark:border-emerald-800">
                  <span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
                  <?= e($proj['status']) ?>
                </span>
                <span class="font-mono-label text-[11px] text-slate-400 dark:text-slate-500"><?= e($proj['highlight']) ?></span>
              </div>

              <h3 class="font-display font-bold text-xl text-slate-950 dark:text-white group-hover:text-emerald-700 dark:group-hover:text-emerald-400 transition-colors">
                <?php if (!empty($proj['url'])): ?>
                  <a href="<?= e($proj['url']) ?>" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5">
                    <span><?= e($proj['name']) ?></span>
                    <?= icon_svg('arrow-up-right', 'w-4 h-4 opacity-60') ?>
                  </a>
                <?php else: ?>
                  <?= e($proj['name']) ?>
                <?php endif; ?>
              </h3>
              <div class="text-xs font-medium text-amber-700 dark:text-amber-400 mt-1"><?= e($proj['category']) ?></div>

              <p class="mt-3 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                <?= e($proj['summary']) ?>
              </p>
            </div>

            <div class="mt-6 pt-4 border-t border-slate-100 dark:border-slate-800/80 space-y-3">
              <div class="flex flex-wrap gap-1.5">
                <?php foreach ($proj['tags'] as $tag): ?>
                  <span class="px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                    <?= e($tag) ?>
                  </span>
                <?php endforeach; ?>
              </div>
              <div class="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <div class="flex items-center gap-1.5">
                  <span>Team:</span>
                  <?php foreach ($proj['contributors'] as $cid): ?>
                    <?php if (isset($teamMap[$cid])): $cm = $teamMap[$cid]; ?>
                      <a href="<?= e($cm['url']) ?>" target="_blank" rel="noopener" title="<?= e($cm['name']) ?> — <?= e($cm['role']) ?>"
                         class="inline-flex items-center justify-center w-6 h-6 rounded-full text-[10px] font-bold bg-slate-900 text-white dark:bg-slate-700 hover:bg-emerald-600 dark:hover:bg-emerald-500 transition-colors">
                        <?= e($cm['initials']) ?>
                      </a>
                    <?php endif; ?>
                  <?php endforeach; ?>
                </div>
                <span class="font-mono-label"><?= e($proj['year']) ?></span>
              </div>
            </div>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <!-- ══ 5. THE INNOVATORS (LEADERSHIP TRIO) ═══════════════════════════════════ -->
  <section id="team" class="py-18 sm:py-24 bg-white dark:bg-[#0B1220] border-y border-slate-200/80 dark:border-slate-800/80">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
        <div>
          <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-emerald-700 dark:text-emerald-400 mb-2">
            04 // The Innovators
          </div>
          <h2 class="font-display font-bold text-3xl sm:text-4xl tracking-tight text-slate-950 dark:text-white">
            The leadership driving iDevMight29K
          </h2>
        </div>
        <p class="text-sm text-slate-600 dark:text-slate-400 max-w-md">
          Each leader maintains a dedicated portfolio connected directly to the iDevMight29K hub and blog.
        </p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
        <?php
        $accentStyles = [
            'emerald' => 'from-emerald-600 to-teal-600 ring-emerald-500/20',
            'amber'   => 'from-amber-500 to-orange-600 ring-amber-500/20',
            'teal'    => 'from-teal-600 to-cyan-600 ring-teal-500/20',
        ];
        foreach ($team as $idx => $m):
            $grad = $accentStyles[$m['accent']] ?? $accentStyles['emerald'];
        ?>
          <article data-reveal style="--reveal-delay: <?= $idx * 75 ?>ms"
                   class="card-lift group rounded-2xl bg-[#FAFBF9] dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 dark:hover:border-emerald-500 p-6 flex flex-col justify-between">
            <div>
              <div class="flex items-center gap-4 mb-5">
                <div class="w-13 h-13 rounded-2xl bg-gradient-to-br <?= $grad ?> ring-4 text-white font-display font-bold text-lg flex items-center justify-center shrink-0 shadow-xs transition-transform duration-200 group-hover:scale-105">
                  <?= e($m['initials']) ?>
                </div>
                <div class="min-w-0">
                  <h3 class="font-display font-bold text-lg text-slate-950 dark:text-white truncate"><?= e($m['name']) ?></h3>
                  <div class="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700 dark:text-emerald-400">
                    <span><?= e($m['role']) ?></span>
                    <span class="text-slate-300 dark:text-slate-600">•</span>
                    <span class="text-slate-500 dark:text-slate-400 font-normal"><?= e($m['alias']) ?></span>
                  </div>
                </div>
              </div>

              <div class="font-mono-label text-[11px] text-slate-500 dark:text-slate-400 mb-3"><?= e($m['subtitle']) ?></div>
              <p class="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                <?= e($m['bio']) ?>
              </p>

              <div class="mt-4 flex flex-wrap gap-1.5">
                <?php foreach ($m['focus'] as $f): ?>
                  <span class="px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300">
                    <?= e($f) ?>
                  </span>
                <?php endforeach; ?>
              </div>
            </div>

            <div class="mt-6 pt-4 border-t border-slate-200/80 dark:border-slate-800 flex items-center justify-between">
              <span class="font-mono-label text-[11px] text-slate-400 dark:text-slate-500 truncate"><?= e(preg_replace('#^https?://#', '', $m['url'])) ?></span>
              <a href="<?= e($m['url']) ?>" target="_blank" rel="noopener"
                 class="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 dark:text-emerald-400 hover:text-emerald-900 dark:hover:text-emerald-300 transition-colors shrink-0">
                <span>Portfolio</span>
                <?= icon_svg('arrow-up-right', 'w-3.5 h-3.5 transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5') ?>
              </a>
            </div>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <!-- ══ 6. LATEST FROM iDevMight29K BLOG ══════════════════════════════════════ -->
  <section id="journal" class="py-18 sm:py-24">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
        <div>
          <div class="font-mono-label text-xs font-semibold uppercase tracking-widest text-emerald-700 dark:text-emerald-400 mb-2">
            05 // iDevMight29K Blog
          </div>
          <h2 class="font-display font-bold text-3xl sm:text-4xl tracking-tight text-slate-950 dark:text-white">
            Dispatches, guides &amp; hackathon stories
          </h2>
        </div>
        <a href="<?= e($blogUrl) ?>" target="_blank" rel="noopener"
           class="group inline-flex items-center gap-1.5 text-sm font-semibold text-emerald-700 dark:text-emerald-400 hover:text-emerald-900 dark:hover:text-emerald-300">
          <span>Explore all articles on the Blog</span>
          <?= icon_svg('arrow-up-right', 'w-4 h-4 transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5') ?>
        </a>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
        <?php foreach ($posts as $idx => $post): ?>
          <?php $author = $teamMap[$post['author']] ?? null; ?>
          <article data-reveal style="--reveal-delay: <?= $idx * 70 ?>ms"
                   class="card-lift group rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 hover:border-emerald-400 dark:hover:border-emerald-600 p-6 flex flex-col justify-between shadow-xs">
            <div>
              <div class="flex items-center justify-between gap-2 text-xs mb-3">
                <span class="px-2.5 py-0.5 rounded-full font-mono-label text-[10.5px] font-semibold bg-amber-50 text-amber-800 border border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/70">
                  <?= e($post['topic']) ?>
                </span>
                <span class="font-mono-label text-slate-400 dark:text-slate-500"><?= e($post['read_time']) ?></span>
              </div>
              <h3 class="font-display font-bold text-lg text-slate-950 dark:text-white leading-snug group-hover:text-emerald-700 dark:group-hover:text-emerald-400 transition-colors">
                <a href="<?= e($blogUrl) ?>/posts/<?= e($post['slug']) ?>/" target="_blank" rel="noopener">
                  <?= e($post['title']) ?>
                </a>
              </h3>
              <p class="mt-2.5 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                <?= e($post['excerpt']) ?>
              </p>
            </div>

            <div class="mt-5 pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
              <?php if ($author): ?>
                <a href="<?= e($author['url']) ?>" target="_blank" rel="noopener" class="font-medium text-slate-700 dark:text-slate-300 hover:text-emerald-700 dark:hover:text-emerald-400">
                  By <?= e($author['name']) ?>
                </a>
              <?php else: ?>
                <span class="text-slate-500">iDevMight29K Team</span>
              <?php endif; ?>
              <span class="font-mono-label text-slate-400 dark:text-slate-500"><?= e($post['date']) ?></span>
            </div>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <!-- ══ 7. PARTNER / CONNECT CALLOUT ══════════════════════════════════════════ -->
  <section id="connect" class="pb-18 sm:pb-24">
    <div class="max-w-6xl mx-auto px-5 sm:px-6">
      <div data-reveal class="relative overflow-hidden rounded-3xl bg-slate-950 dark:bg-slate-900 border border-slate-800 px-6 py-12 sm:px-12 sm:py-14 text-white">
        <div aria-hidden="true" class="pointer-events-none absolute -top-20 -right-16 w-72 h-72 rounded-full bg-emerald-500/20 blur-3xl animate-soft-float"></div>
        <div aria-hidden="true" class="pointer-events-none absolute -bottom-24 left-12 w-64 h-64 rounded-full bg-amber-500/15 blur-3xl animate-soft-float-delayed"></div>

        <div class="relative grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div class="lg:col-span-8 space-y-3">
            <div class="font-mono-label text-xs uppercase tracking-widest text-emerald-400">Collaborate · Sponsor · Build</div>
            <h2 class="font-display font-bold text-2xl sm:text-4xl tracking-tight leading-tight">
              Partner with iDevMight29K on hackathons, community tech, or custom systems.
            </h2>
            <p class="text-sm sm:text-base text-slate-300 max-w-2xl leading-relaxed">
              Whether you are organizing an innovation challenge, looking for sharp builders, or supporting digital awareness across Zimbabwe — reach out or follow <span class="font-mono-label text-emerald-300"><?= e($eco['brand']['handle']) ?></span>.
            </p>
          </div>
          <div class="lg:col-span-4 flex flex-col sm:flex-row lg:flex-col gap-3 lg:items-end">
            <a href="mailto:<?= e($eco['brand']['email']) ?>"
               class="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl text-sm font-semibold bg-emerald-500 hover:bg-emerald-400 text-slate-950 transition-colors shadow-sm">
              <?= icon_svg('mail', 'w-4 h-4') ?>
              <span><?= e($eco['brand']['email']) ?></span>
            </a>
            <a href="<?= e($blogUrl) ?>" target="_blank" rel="noopener"
               class="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl text-sm font-semibold bg-white/10 hover:bg-white/15 border border-white/15 text-white transition-colors">
              <span>Follow Our Trail on the Blog</span>
              <?= icon_svg('arrow-up-right', 'w-4 h-4') ?>
            </a>
          </div>
        </div>
      </div>
    </div>
  </section>

</main>

<?php require __DIR__ . '/../partials/footer.php'; ?>

