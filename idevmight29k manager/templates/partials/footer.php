<?php
/**
 * Shared MPAS · iDevMight29K Ecosystem Footer — identical cross-linking graph across all 5 sites.
 * Expected variables: $eco, $team, $siteKey, $assetPrefix
 */
$assetPrefix = $assetPrefix ?? './assets';
?>
<footer class="mt-auto border-t border-slate-200 dark:border-slate-800/90 bg-white dark:bg-[#0A101E]">
  <div class="max-w-6xl mx-auto px-5 sm:px-6 py-12 sm:py-14">
    <div class="grid grid-cols-1 md:grid-cols-12 gap-10 pb-10 border-b border-slate-200/80 dark:border-slate-800/80">
      <!-- Brand Summary -->
      <div class="md:col-span-5 space-y-4">
        <div class="flex items-center gap-3">
          <img src="<?= e($assetPrefix) ?>/logo.svg" alt="iDevMight29K emblem" width="36" height="36" class="w-9 h-9 rounded-lg" />
          <div>
            <div class="font-display font-bold text-lg text-slate-900 dark:text-white leading-none">iDevMight29K</div>
            <div class="font-mono-label text-[11px] text-emerald-700 dark:text-emerald-400 mt-1">INNOVATION FOUNDATION · UNDER <?= e($eco['brand']['parent_org']) ?></div>
          </div>
        </div>
        <p class="text-sm text-slate-600 dark:text-slate-400 leading-relaxed max-w-md">
          Architecting resilient digital systems for the local context and beyond — scaling revenue infrastructure, championing cyber etiquette, and proving that <strong class="text-slate-800 dark:text-slate-200 font-semibold">Knowledge is Power</strong>.
        </p>
        <div class="flex flex-wrap items-center gap-2 pt-1">
          <a href="mailto:<?= e($eco['brand']['email']) ?>"
             class="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-full border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:border-emerald-500 hover:text-emerald-700 dark:hover:text-emerald-300 transition-colors">
            <?= icon_svg('mail', 'w-3.5 h-3.5') ?>
            <span><?= e($eco['brand']['email']) ?></span>
          </a>
          <span class="text-xs font-mono-label text-slate-500 dark:text-slate-500"><?= e($eco['brand']['location']) ?></span>
        </div>
      </div>

      <!-- Ecosystem Properties (Bidirectional Google Crawl Graph!) -->
      <div class="md:col-span-4 space-y-3">
        <h3 class="font-mono-label text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">iDevMight29K Ecosystem</h3>
        <ul class="space-y-2 text-sm">
          <li>
            <a href="<?= e($eco['sites']['idevmight29k']['url']) ?>" <?= $siteKey === 'idevmight29k' ? 'aria-current="page"' : '' ?>
               class="inline-flex items-center gap-1.5 text-slate-700 dark:text-slate-300 hover:text-emerald-700 dark:hover:text-emerald-400 transition-colors <?= $siteKey === 'idevmight29k' ? 'font-semibold text-emerald-700 dark:text-emerald-400' : '' ?>">
              <span>iDevMight29K Official Hub</span>
              <?= $siteKey === 'idevmight29k' ? '<span class="text-[10px] font-mono-label px-1.5 py-0.5 rounded bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">Here</span>' : icon_svg('arrow-up-right', 'w-3.5 h-3.5 opacity-60') ?>
            </a>
          </li>
          <li>
            <a href="<?= e($eco['sites']['idevmight29kblog']['url']) ?>" target="_blank" rel="noopener"
               class="inline-flex items-center gap-1.5 text-slate-700 dark:text-slate-300 hover:text-emerald-700 dark:hover:text-emerald-400 transition-colors">
              <span>iDevMight29K Official Blog</span>
              <?= icon_svg('arrow-up-right', 'w-3.5 h-3.5 opacity-60') ?>
            </a>
          </li>
          <?php foreach ($team as $m): ?>
            <li>
              <a href="<?= e($m['url']) ?>" target="_blank" rel="noopener"
                 class="inline-flex items-center gap-1.5 text-slate-700 dark:text-slate-300 hover:text-emerald-700 dark:hover:text-emerald-400 transition-colors">
                <span><?= e($m['name']) ?> <span class="text-slate-400 dark:text-slate-500">— <?= e($m['role']) ?></span></span>
                <?= icon_svg('arrow-up-right', 'w-3.5 h-3.5 opacity-60') ?>
              </a>
            </li>
          <?php endforeach; ?>
        </ul>
      </div>

      <!-- Social Profiles (@idevmight29k) -->
      <div class="md:col-span-3 space-y-3">
        <h3 class="font-mono-label text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Follow <?= e($eco['brand']['handle']) ?></h3>
        <div class="flex flex-wrap gap-2">
          <?php foreach ($eco['socials'] as $soc): ?>
            <a href="<?= e($soc['url']) ?>" target="_blank" rel="me noopener noreferrer"
               class="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 hover:bg-emerald-50 text-slate-700 hover:text-emerald-800 border border-transparent hover:border-emerald-200 dark:bg-slate-800/80 dark:text-slate-300 dark:hover:bg-emerald-950/60 dark:hover:text-emerald-300 dark:hover:border-emerald-800 transition-colors">
              <span><?= e($soc['name']) ?></span>
              <?= icon_svg('arrow-up-right', 'w-3 h-3 opacity-60') ?>
            </a>
          <?php endforeach; ?>
        </div>
        <p class="text-xs text-slate-500 dark:text-slate-500 pt-2">
          Tech for All · Knowledge is Power
        </p>
      </div>
    </div>

    <div class="pt-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs text-slate-500 dark:text-slate-500">
      <p>&copy; <?= date('Y') ?> <?= e($eco['brand']['name']) ?> Foundation (under <?= e($eco['brand']['parent_org']) ?>). Built for impact.</p>
      <p class="font-mono-label">Static Edge · Zero Bloat · Google Knowledge Graph Ready</p>
    </div>
  </div>
</footer>

<script src="<?= e($assetPrefix) ?>/site.js" defer></script>
</body>
</html>

