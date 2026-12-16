<?php
require_once('/var/www/html/ci_guard.php');
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
    <title>MSpot × Okum • Wrapped 2026</title>
    <link rel="icon" href="data:," />
    <link rel="stylesheet" href="assets/wrapped.css?v=1" />
</head>
<body>
    <!-- Ambient Reactive Backdrop -->
    <div class="ambient-stage" id="ambientStage">
        <div class="orb orb-a"></div>
        <div class="orb orb-b"></div>
        <div class="orb orb-c"></div>
        <div class="grain-overlay"></div>
    </div>

    <!-- Top Chrome -->
    <header class="top-chrome">
        <div class="chrome-left">
            <a href="/" class="chrome-btn" title="Back to Gateway">
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M19 12H5"/><polyline points="12 19 5 12 12 5"/>
                </svg>
                <span>Gateway</span>
            </a>
            <div class="brand-pill">
                <span class="brand-dot"></span>
                <span>MSpot × Okum <b>2026</b></span>
            </div>
        </div>

        <div class="chrome-center">
            <div class="mode-switch" role="tablist">
                <button class="mode-btn active" id="btnModeStory" type="button">Story Deck</button>
                <button class="mode-btn" id="btnModeExplore" type="button">Full Archive</button>
            </div>
        </div>

        <div class="chrome-right">
            <button class="sound-pill" id="btnAudioToggle" type="button" title="Toggle Soundtrack (M)">
                <span class="eq-bars" id="audioEq"><i></i><i></i><i></i></span>
                <span class="sound-label" id="audioLabel">Sound Off</span>
            </button>
            <button class="chrome-btn icon-only" id="btnRefresh" type="button" title="Refresh Live Data">
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                    <polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>
                </svg>
            </button>
        </div>
    </header>

    <!-- Loading Overlay -->
    <div class="loading-screen" id="loadingScreen">
        <div class="vinyl-loader">
            <div class="vinyl-disc"></div>
        </div>
        <h2>Unwrapping Your 2026 Sound...</h2>
        <p>Merging MSpot, Okum Desktop, Master Pi 4 &amp; Galaxy A17</p>
    </div>

    <!-- STORY MODE -->
    <main class="story-shell" id="storyShell" style="display:none;">
        <button class="nav-arrow nav-prev" id="btnPrevSlide" type="button" aria-label="Previous slide">
            <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="15 18 9 12 15 6"/>
            </svg>
        </button>

        <section class="story-viewport" id="storyViewport">
            <!-- Progress Bars -->
            <div class="story-progress-bar" id="storyProgressBar"></div>

            <!-- Sub-bar inside card -->
            <div class="story-meta-bar">
                <span class="slide-chapter" id="slideChapter">01 / 11 • INTRO</span>
                <div class="story-mini-controls">
                    <button class="mini-ctrl" id="btnPauseStory" type="button" title="Pause / Resume Auto-Advance (Space)">
                        <svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor" id="pauseIcon">
                            <rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/>
                        </svg>
                    </button>
                </div>
            </div>

            <!-- Dynamic Slide Stage -->
            <div class="slide-stage" id="slideStage"></div>

            <!-- Tap Zones for mobile / quick nav -->
            <div class="story-footer-hint">
                <span id="storyHintText">Use ← → keys, swipe, or tap arrows • Click any track to preview</span>
                <span class="now-playing-mini" id="nowPlayingMini"></span>
            </div>
        </section>

        <button class="nav-arrow nav-next" id="btnNextSlide" type="button" aria-label="Next slide">
            <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="9 18 15 12 9 6"/>
            </svg>
        </button>
    </main>

    <!-- FULL ARCHIVE / EXPLORER MODE -->
    <main class="explore-shell" id="exploreShell" style="display:none;">
        <div class="explore-container" id="exploreContainer"></div>
    </main>

    <!-- Persistent Mini Audio Dock (Explorer Mode / Active Preview) -->
    <div class="audio-dock" id="audioDock" style="display:none;">
        <img class="dock-art" id="dockArt" src="" alt="" />
        <div class="dock-info">
            <div class="dock-title" id="dockTitle">Select a track</div>
            <div class="dock-artist" id="dockArtist">MSpot Wrapped 2026</div>
        </div>
        <div class="dock-progress-wrap">
            <div class="dock-progress-bg"><div class="dock-progress-fill" id="dockProgressFill"></div></div>
        </div>
        <button class="dock-btn" id="dockPlayPause" type="button" aria-label="Play or Pause">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>
        </button>
        <button class="dock-btn subtle" id="dockClose" type="button" aria-label="Stop Audio">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
    </div>

    <!-- Hidden Audio Element -->
    <audio id="wrappedAudio" preload="none" crossorigin="anonymous"></audio>

    <script src="assets/poster.js?v=1"></script>
    <script src="assets/wrapped.js?v=1"></script>
</body>
</html>

