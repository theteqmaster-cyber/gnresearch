import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'models/sprite_atlas.dart';
import 'models/character_data.dart';
import 'game/fighter.dart';
import 'game/game_arena.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([
    DeviceOrientation.landscapeLeft,
    DeviceOrientation.landscapeRight,
  ]);
  runApp(const NarutoSenkiPCApp());
}

class NarutoSenkiPCApp extends StatelessWidget {
  const NarutoSenkiPCApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Naruto Senki - PC Edition',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark().copyWith(
        scaffoldBackgroundColor: const Color(0xFF0F141C),
        colorScheme: const ColorScheme.dark(
          primary: Colors.deepOrange,
          secondary: Colors.amber,
        ),
      ),
      home: const MainMenuScreen(),
    );
  }
}

class MainMenuScreen extends StatefulWidget {
  const MainMenuScreen({super.key});

  @override
  State<MainMenuScreen> createState() => _MainMenuScreenState();
}

class _MainMenuScreenState extends State<MainMenuScreen> {
  final List<String> _characters = ['Naruto', 'Sasuke', 'Choji'];
  String _selectedPlayer = 'Naruto';
  String _selectedEnemy = 'Sasuke';
  bool _isLoading = false;
  String _loadingStatus = '';

  Future<void> _startBattle() async {
    setState(() {
      _isLoading = true;
      _loadingStatus = 'Loading character assets & movesets...';
    });

    try {
      // 1. Load Player Assets
      final playerAtlas = await SpriteAtlas.load(
        imagePath: 'assets/Element/$_selectedPlayer/$_selectedPlayer.png',
        plistPath: 'assets/Element/$_selectedPlayer/$_selectedPlayer.plist',
      );
      final playerConfig = await CharacterConfig.load(
        'assets/Element/$_selectedPlayer/$_selectedPlayer.xml',
        _selectedPlayer,
      );

      // 2. Load Enemy Assets
      final enemyAtlas = await SpriteAtlas.load(
        imagePath: 'assets/Element/$_selectedEnemy/$_selectedEnemy.png',
        plistPath: 'assets/Element/$_selectedEnemy/$_selectedEnemy.plist',
      );
      final enemyConfig = await CharacterConfig.load(
        'assets/Element/$_selectedEnemy/$_selectedEnemy.xml',
        _selectedEnemy,
      );

      // 3. Load Background Tile
      ui.Image? bgImage;
      try {
        final ByteData bgData = await rootBundle.load('assets/Tiles/map_bg1.png');
        final ui.Codec codec = await ui.instantiateImageCodec(bgData.buffer.asUint8List());
        final ui.FrameInfo fi = await codec.getNextFrame();
        bgImage = fi.image;
      } catch (_) {}

      final player = Fighter(
        name: _selectedPlayer,
        atlas: playerAtlas,
        config: playerConfig,
        position: const Offset(200, 360),
        isPlayer: true,
        isFacingRight: true,
      );

      final enemy = Fighter(
        name: _selectedEnemy,
        atlas: enemyAtlas,
        config: enemyConfig,
        position: const Offset(550, 360),
        isPlayer: false,
        isFacingRight: false,
      );

      if (!mounted) return;

      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (context) => Scaffold(
            body: GameArena(
              player: player,
              enemy: enemy,
              backgroundTile: bgImage,
              onExit: () => Navigator.of(context).pop(),
            ),
          ),
        ),
      );
    } catch (e, stack) {
      debugPrint('Error starting battle: $e\n$stack');
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Failed to load battle: $e'),
            backgroundColor: Colors.redAccent,
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            colors: [const Color(0xFF0D131A), const Color(0xFF1E2836)],
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
          ),
        ),
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  // Game Title
                  Image.asset(
                    'assets/logo.png',
                    height: 90,
                    errorBuilder: (_, __, ___) => const Text(
                      'NARUTO SENKI',
                      style: TextStyle(
                        fontSize: 42,
                        fontWeight: FontWeight.w900,
                        color: Colors.orangeAccent,
                        letterSpacing: 3,
                      ),
                    ),
                  ),

                  const SizedBox(height: 10),
                  const Text(
                    'LINUX & PC NATIVE EDITION (FLUTTER ENGINE)',
                    style: TextStyle(
                      color: Colors.amberAccent,
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                      letterSpacing: 2,
                    ),
                  ),

                  const SizedBox(height: 30),

                  // Selection Row
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      // Player Select
                      _buildSelector(
                        title: 'PLAYER 1',
                        selected: _selectedPlayer,
                        color: Colors.cyanAccent,
                        onChanged: (val) => setState(() => _selectedPlayer = val),
                      ),

                      const SizedBox(width: 40),

                      const Text(
                        'VS',
                        style: TextStyle(
                          fontSize: 32,
                          fontWeight: FontWeight.w900,
                          color: Colors.redAccent,
                          fontStyle: FontStyle.italic,
                        ),
                      ),

                      const SizedBox(width: 40),

                      // Enemy Select
                      _buildSelector(
                        title: 'CPU ENEMY',
                        selected: _selectedEnemy,
                        color: Colors.orangeAccent,
                        onChanged: (val) => setState(() => _selectedEnemy = val),
                      ),
                    ],
                  ),

                  const SizedBox(height: 35),

                  // Controls Guide
                  Container(
                    width: 580,
                    padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
                    decoration: BoxDecoration(
                      color: Colors.black.withOpacity(0.5),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: Colors.white24),
                    ),
                    child: Column(
                      children: const [
                        Text(
                          'KEYBOARD CONTROLS',
                          style: TextStyle(
                            color: Colors.white70,
                            fontWeight: FontWeight.bold,
                            fontSize: 12,
                            letterSpacing: 1.5,
                          ),
                        ),
                        SizedBox(height: 6),
                        Text(
                          'Movement: W, A, S, D  |  Attack: J\nJutsu Skills: U (Skill 1), I (Skill 2), O (Skill 3)  |  Ougi: Space / L',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: Colors.amberAccent, fontSize: 13, height: 1.4),
                        ),
                      ],
                    ),
                  ),

                  const SizedBox(height: 30),

                  // Launch Button
                  _isLoading
                      ? Column(
                          children: [
                            const CircularProgressIndicator(color: Colors.deepOrange),
                            const SizedBox(height: 10),
                            Text(
                              _loadingStatus,
                              style: const TextStyle(color: Colors.white70, fontSize: 13),
                            ),
                          ],
                        )
                      : ElevatedButton(
                          onPressed: _startBattle,
                          style: ElevatedButton.styleFrom(
                            backgroundColor: Colors.deepOrange,
                            foregroundColor: Colors.white,
                            padding: const EdgeInsets.symmetric(horizontal: 50, vertical: 16),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(30),
                            ),
                            elevation: 8,
                            shadowColor: Colors.deepOrange.withOpacity(0.6),
                          ),
                          child: const Text(
                            'START BATTLE',
                            style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900, letterSpacing: 2),
                          ),
                        ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildSelector({
    required String title,
    required String selected,
    required Color color,
    required ValueChanged<String> onChanged,
  }) {
    return Container(
      width: 200,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.black.withOpacity(0.4),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: color.withOpacity(0.6), width: 2),
      ),
      child: Column(
        children: [
          Text(
            title,
            style: TextStyle(color: color, fontWeight: FontWeight.w900, fontSize: 13),
          ),
          const SizedBox(height: 10),
          DropdownButton<String>(
            value: selected,
            dropdownColor: const Color(0xFF1B232E),
            isExpanded: true,
            style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16),
            underline: const SizedBox(),
            items: _characters.map((char) {
              return DropdownMenuItem(
                value: char,
                child: Text(char),
              );
            }).toList(),
            onChanged: (val) {
              if (val != null) onChanged(val);
            },
          ),
        ],
      ),
    );
  }
}
