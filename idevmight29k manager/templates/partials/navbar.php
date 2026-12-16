<?php
/**
 * Shared Sticky Editorial Navbar — consistent across all 5 iDevMight29K properties.
 * Expected variables: $eco, $siteKey, $navItems, $assetPrefix
 */
$hubUrl  = $eco['sites']['idevmight29k']['url'];
$blogUrl = $eco['sites']['idevmight29kblog']['url'];
$assetPrefix = $assetPrefix ?? './assets';
?>
<header class="sticky top-0 z-50 border-b border-slate-200/80 dark:border-slate-800/80 bg-[#FAFBF9]/85 dark:bg-[#080D18]/85 backdrop-blur-md">
  <div class="max-w-6xl mx-auto px-5 sm:px-6 h-16 flex items-center justify-between gap-4">
    <!-- Brand Lockup -->
    <a href="<?= $siteKey === 'idevmight29k' ? '#top' : e($hubUrl) ?>" class="group flex items-center gap-3 min-w-0">
      <img src="<?= e($assetPrefix) ?>/logo.svg" alt="iDevMight29K emblem" width="34" height="34" class="w-8 h-8 sm:w-9 sm:h-9 rounded-lg shadow-xs transition-transform duration-200 group-hover:scale-105" />
      <div class="leading-tight truncate">
        <div class="flex items-center gap-2">
          <span class="font-display font-bold text-base sm:text-lg tracking-tight text-slate-900 dark:text-white">iDevMight29K</span>
          <span class="hidden sm:inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-mono-label font-semibold uppercase tracking-wider bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/70 dark:text-emerald-300 dark:border-emerald-800/80">MPAS</span>
        </div>
      </div>
    </a>

    <!-- Desktop Navigation -->
    <nav aria-label="Primary navigation" class="hidden md:flex items-center gap-1">
      <?php foreach ($navItems as $item): ?>
        <?php $ext = !empty($item['external']); ?>
        <a href="<?= e($item['href']) ?>"
           <?= $ext ? 'target="_blank" rel="noopener"' : '' ?>
           class="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium text-slate-600 hover:text-slate-950 hover:bg-slate-900/5 dark:text-slate-300 dark:hover:text-white dark:hover:bg-white/5 transition-colors">
          <?= e($item['label']) ?>
          <?php if ($ext): ?>
            <?= icon_svg('arrow-up-right', 'w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400') ?>
          <?php endif; ?>
        </a>
      <?php endforeach; ?>
    </nav>

    <!-- Right Controls: Theme Toggle + CTA + Mobile Hamburger -->
    <div class="flex items-center gap-2">
      <button type="button" data-theme-toggle aria-label="Toggle color theme" aria-pressed="false"
              class="p-2 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 hover:border-emerald-400 dark:hover:border-emerald-500 hover:text-emerald-700 dark:hover:text-emerald-300 transition-colors cursor-pointer">
        <span data-icon-sun class="hidden"><?= icon_svg('sun', 'w-4 h-4') ?></span>
        <span data-icon-moon><?= icon_svg('moon', 'w-4 h-4') ?></span>
      </button>

      <?php if ($siteKey !== 'idevmight29kblog'): ?>
        <a href="<?= e($blogUrl) ?>" target="_blank" rel="noopener"
           class="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-slate-900 text-white hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500 transition-colors shadow-xs">
          <span>Read Blog</span>
          <?= icon_svg('arrow-up-right', 'w-3.5 h-3.5') ?>
        </a>
      <?php endif; ?>

      <button type="button" data-mobile-nav-toggle aria-label="Open menu" aria-expanded="false"
              class="md:hidden p-2 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 cursor-pointer">
        <?= icon_svg('menu', 'w-5 h-5') ?>
      </button>
    </div>
  </div>

  <!-- Mobile Dropdown Drawer -->
  <div id="mobileNavPanel" class="hidden md:hidden border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-[#0B1220]">
    <div class="max-w-6xl mx-auto px-5 py-3 flex flex-col gap-1">
      <?php foreach ($navItems as $item): ?>
        <?php $ext = !empty($item['external']); ?>
        <a href="<?= e($item['href']) ?>" <?= $ext ? 'target="_blank" rel="noopener"' : '' ?>
           class="flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-emerald-50 dark:hover:bg-slate-800/70">
          <span><?= e($item['label']) ?></span>
          <?php if ($ext): ?><?= icon_svg('arrow-up-right', 'w-4 h-4 text-emerald-600 dark:text-emerald-400') ?><?php endif; ?>
        </a>
      <?php endforeach; ?>
    </div>
  </div>
</header>

