<?php
/**
 * Shared <head> partial — Complete SEO, Open Graph, Twitter Cards, Schema.org JSON-LD,
 * zero-FOUC Light/Dark mode initializer, and pre-compiled Tailwind CSS.
 *
 * Expected variables: $eco, $team, $siteKey, $pageTitle, $pageDesc, $canonicalUrl, $assetPrefix
 */
$assetPrefix = $assetPrefix ?? './assets';
$ogType = $ogType ?? 'website';
$extraJsonLdNodes = $extraJsonLdNodes ?? [];
$ogImage = rtrim($eco['sites'][$siteKey]['url'], '/') . '/assets/og-card.png';
$jsonLd  = build_jsonld_graph($eco, $team, $siteKey, $canonicalUrl, $pageTitle, $pageDesc, $extraJsonLdNodes);
?>
<!DOCTYPE html>
<html lang="en" class="scroll-smooth">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title><?= e($pageTitle) ?></title>
  <meta name="description" content="<?= e($pageDesc) ?>" />
  <meta name="keywords" content="iDevMight29K, MPAS, Zimbabwe innovation foundation, Mphathisi Ndlovu, Siyabonga Khumalo, Vongai Mukwakwambi, AI Zimbabwe, Cyber Etiquette, Tech for All, ZimKnows, EXORNET, mBoard" />
  <meta name="author" content="iDevMight29K under MPAS" />
  <meta name="robots" content="index, follow, max-image-preview:large" />
  <?php if (!empty($eco['brand']['google_site_verification'])): ?>
  <meta name="google-site-verification" content="<?= e($eco['brand']['google_site_verification']) ?>" />
  <?php endif; ?>
  <link rel="canonical" href="<?= e($canonicalUrl) ?>" />
  <meta name="theme-color" content="#059669" />

  <!-- Open Graph / Social Previews (WhatsApp, LinkedIn, Facebook, X) -->
  <meta property="og:type" content="<?= e($ogType) ?>" />
  <meta property="og:site_name" content="<?= e($eco['brand']['name']) ?> — <?= e($eco['brand']['parent_org']) ?>" />
  <meta property="og:title" content="<?= e($pageTitle) ?>" />
  <meta property="og:description" content="<?= e($pageDesc) ?>" />
  <meta property="og:url" content="<?= e($canonicalUrl) ?>" />
  <meta property="og:image" content="<?= e($ogImage) ?>" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:site" content="<?= e($eco['brand']['handle']) ?>" />
  <meta name="twitter:title" content="<?= e($pageTitle) ?>" />
  <meta name="twitter:description" content="<?= e($pageDesc) ?>" />
  <meta name="twitter:image" content="<?= e($ogImage) ?>" />

  <link rel="icon" type="image/svg+xml" href="<?= e($assetPrefix) ?>/logo.svg" />

  <!-- Fast, non-blocking Google Fonts with clean system fallback -->
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet" />

  <!-- Zero-FOUC Light/Dark initializer (defaults to clean Light Editorial!) -->
  <script>
    (function(){
      try {
        var t = localStorage.getItem('idevmight29k_theme');
        if (t === 'dark') document.documentElement.classList.add('dark');
      } catch(e) {}
    })();
  </script>

  <!-- Pre-compiled minified Tailwind CSS (~14 KB, zero runtime compiler!) -->
  <link rel="stylesheet" href="<?= e($assetPrefix) ?>/site.css" />

  <!-- Interconnected Schema.org Knowledge Graph -->
  <script type="application/ld+json">
<?= $jsonLd . "\n" ?>
  </script>
</head>
<body class="min-h-screen flex flex-col selection:bg-emerald-500/20 selection:text-emerald-900 dark:selection:text-emerald-200">
  <div id="scrollProgress" aria-hidden="true"></div>

