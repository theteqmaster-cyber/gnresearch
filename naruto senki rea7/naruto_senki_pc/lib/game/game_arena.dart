import 'dart:math' as math;
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';
import 'fighter.dart';

class DamageNumber {
  Offset position;
  final double damage;
  double opacity = 1.0;
  double offsetY = 0.0;

  DamageNumber({required this.position, required this.damage});

  void update(double dt) {
    offsetY -= 45.0 * dt;
    opacity = (opacity - 1.2 * dt).clamp(0.0, 1.0);
  }
}

class GameArena extends StatefulWidget {
  final Fighter player;
  final Fighter enemy;
  final ui.Image? backgroundTile;
  final VoidCallback onExit;

  const GameArena({
    super.key,
    required this.player,
    required this.enemy,
    this.backgroundTile,
    required this.onExit,
  });

  @override
  State<GameArena> createState() => _GameArenaState();
}

class _GameArenaState extends State<GameArena> with SingleTickerProviderStateMixin {
  late Ticker _ticker;
  Duration _lastTick = Duration.zero;

  // Input states
  final Set<LogicalKeyboardKey> _pressedKeys = {};
  final FocusNode _focusNode = FocusNode();

  final List<DamageNumber> _damageNumbers = [];
  double _cameraOffsetX = 0.0;

  // AI cooldown timer
  double _aiAttackCooldown = 1.0;

  @override
  void initState() {
    super.initState();

    widget.player.onHitLanded = (pos, dmg) {
      setState(() {
        _damageNumbers.add(DamageNumber(position: pos, damage: dmg));
      });
    };

    widget.enemy.onHitLanded = (pos, dmg) {
      setState(() {
        _damageNumbers.add(DamageNumber(position: pos, damage: dmg));
      });
    };

    _ticker = createTicker((elapsed) {
      if (_lastTick == Duration.zero) {
        _lastTick = elapsed;
        return;
      }
      final double dt = (elapsed - _lastTick).inMicroseconds / 1000000.0;
      _lastTick = elapsed;
      _updateGame(dt.clamp(0.001, 0.05));
    });

    _ticker.start();
  }

  @override
  void dispose() {
    _ticker.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  void _updateGame(double dt) {
    final player = widget.player;
    final enemy = widget.enemy;

    // 1. Process Player Input
    if (!player.isDead && !player.isHurt && !player.isAttacking) {
      double vx = 0.0;
      double vy = 0.0;
      const double speed = 190.0;

      if (_pressedKeys.contains(LogicalKeyboardKey.keyA) || _pressedKeys.contains(LogicalKeyboardKey.arrowLeft)) {
        vx -= speed;
        player.isFacingRight = false;
      }
      if (_pressedKeys.contains(LogicalKeyboardKey.keyD) || _pressedKeys.contains(LogicalKeyboardKey.arrowRight)) {
        vx += speed;
        player.isFacingRight = true;
      }
      if (_pressedKeys.contains(LogicalKeyboardKey.keyW) || _pressedKeys.contains(LogicalKeyboardKey.arrowUp)) {
        vy -= speed * 0.7;
      }
      if (_pressedKeys.contains(LogicalKeyboardKey.keyS) || _pressedKeys.contains(LogicalKeyboardKey.arrowDown)) {
        vy += speed * 0.7;
      }

      if (vx != 0 || vy != 0) {
        player.position = Offset(
          (player.position.dx + vx * dt).clamp(50.0, 1600.0),
          (player.position.dy + vy * dt).clamp(240.0, 480.0),
        );
        player.setAction('Walk');
      } else {
        player.setAction('Idle');
      }
    }

    // 2. Simple Enemy AI
    if (!enemy.isDead && !enemy.isHurt) {
      _aiAttackCooldown -= dt;
      final double dx = player.position.dx - enemy.position.dx;
      final double dy = player.position.dy - enemy.position.dy;
      final double dist = math.sqrt(dx * dx + dy * dy);

      enemy.isFacingRight = dx > 0;

      if (dist > 90 && !enemy.isAttacking) {
        // Walk towards player
        final double speed = 110.0;
        enemy.position = Offset(
          enemy.position.dx + (dx / dist) * speed * dt,
          enemy.position.dy + (dy / dist) * (speed * 0.6) * dt,
        );
        enemy.setAction('Walk');
      } else if (!enemy.isAttacking && _aiAttackCooldown <= 0) {
        // Attack
        _aiAttackCooldown = 1.4 + math.Random().nextDouble();
        final List<String> available = ['nAttack'];
        if (enemy.canUseSkill('skill01')) available.add('skill01');
        if (enemy.canUseSkill('skill02')) available.add('skill02');

        final String choice = available[math.Random().nextInt(available.length)];
        enemy.triggerAttack(choice, player);
      }
    }

    // 3. Update Entities
    player.update(dt);
    enemy.update(dt);

    // 4. Update Damage Numbers
    for (int i = _damageNumbers.length - 1; i >= 0; i--) {
      _damageNumbers[i].update(dt);
      if (_damageNumbers[i].opacity <= 0.05) {
        _damageNumbers.removeAt(i);
      }
    }

    // 5. Smooth Camera Following Player
    final screenWidth = MediaQuery.of(context).size.width;
    final targetCameraX = player.position.dx - screenWidth / 2;
    _cameraOffsetX += (targetCameraX - _cameraOffsetX) * 0.1;
    _cameraOffsetX = _cameraOffsetX.clamp(0.0, 1600.0 - screenWidth);

    setState(() {});
  }

  void _onKeyEvent(KeyEvent event) {
    if (event is KeyDownEvent) {
      _pressedKeys.add(event.logicalKey);

      // Attack triggers
      if (event.logicalKey == LogicalKeyboardKey.keyJ) {
        widget.player.triggerAttack('nAttack', widget.enemy);
      } else if (event.logicalKey == LogicalKeyboardKey.keyU) {
        widget.player.triggerAttack('skill01', widget.enemy);
      } else if (event.logicalKey == LogicalKeyboardKey.keyI) {
        widget.player.triggerAttack('skill02', widget.enemy);
      } else if (event.logicalKey == LogicalKeyboardKey.keyO) {
        widget.player.triggerAttack('skill03', widget.enemy);
      } else if (event.logicalKey == LogicalKeyboardKey.keyL || event.logicalKey == LogicalKeyboardKey.space) {
        widget.player.triggerAttack('skill04', widget.enemy);
      }
    } else if (event is KeyUpEvent) {
      _pressedKeys.remove(event.logicalKey);
    }
  }

  @override
  Widget build(BuildContext context) {
    return KeyboardListener(
      focusNode: _focusNode,
      autofocus: true,
      onKeyEvent: _onKeyEvent,
      child: Stack(
        children: [
          // Game Canvas
          CustomPaint(
            size: Size.infinite,
            painter: _ArenaPainter(
              player: widget.player,
              enemy: widget.enemy,
              cameraOffsetX: _cameraOffsetX,
              backgroundTile: widget.backgroundTile,
              damageNumbers: _damageNumbers,
            ),
          ),

          // HUD Overlay
          _buildHUD(),
        ],
      ),
    );
  }

  Widget _buildHUD() {
    final player = widget.player;
    final enemy = widget.enemy;

    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
        child: Column(
          children: [
            // Top Status Bars
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                // Player Status
                _buildFighterCard(player, isLeft: true),

                // Exit Button
                ElevatedButton.icon(
                  onPressed: widget.onExit,
                  icon: const Icon(Icons.arrow_back, size: 16),
                  label: const Text('Menu'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.black54,
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                ),

                // Enemy Status
                _buildFighterCard(enemy, isLeft: false),
              ],
            ),

            const Spacer(),

            // Controls Hint for PC
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
              decoration: BoxDecoration(
                color: Colors.black.withOpacity(0.65),
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: Colors.white24),
              ),
              child: const Text(
                'WASD: Move  |  J: Normal Combo  |  U: Skill 1  |  I: Skill 2  |  O: Skill 3  |  L / Space: Ultimate',
                style: TextStyle(color: Colors.amberAccent, fontSize: 13, fontWeight: FontWeight.bold),
              ),
            ),

            const SizedBox(height: 12),

            // On-screen Touch / Clickable Action Buttons
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                _buildSkillBtn('Skill 1', 'skill01', Colors.blueAccent),
                const SizedBox(width: 10),
                _buildSkillBtn('Skill 2', 'skill02', Colors.purpleAccent),
                const SizedBox(width: 10),
                _buildSkillBtn('Skill 3', 'skill03', Colors.tealAccent),
                const SizedBox(width: 10),
                _buildSkillBtn('Ougi!', 'skill04', Colors.deepOrangeAccent),
                const SizedBox(width: 20),
                // Big Combo button
                GestureDetector(
                  onTap: () => widget.player.triggerAttack('nAttack', widget.enemy),
                  child: Container(
                    width: 72,
                    height: 72,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      gradient: const RadialGradient(
                        colors: [Colors.orange, Colors.deepOrange],
                      ),
                      boxShadow: [
                        BoxShadow(color: Colors.orange.withOpacity(0.5), blurRadius: 10),
                      ],
                    ),
                    alignment: Alignment.center,
                    child: const Text(
                      'ATTACK\n(J)',
                      textAlign: TextAlign.center,
                      style: TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 13),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildFighterCard(Fighter f, {required bool isLeft}) {
    final hpPct = (f.hp / f.maxHp).clamp(0.0, 1.0);
    final chakraPct = (f.chakra / f.maxChakra).clamp(0.0, 1.0);

    return Container(
      width: 240,
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: Colors.black.withOpacity(0.75),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: isLeft ? Colors.blueAccent : Colors.redAccent, width: 2),
      ),
      child: Column(
        crossAxisAlignment: isLeft ? CrossAxisAlignment.start : CrossAxisAlignment.end,
        children: [
          Text(
            f.name.toUpperCase(),
            style: TextStyle(
              color: isLeft ? Colors.cyanAccent : Colors.orangeAccent,
              fontWeight: FontWeight.w900,
              fontSize: 15,
            ),
          ),
          const SizedBox(height: 5),
          // HP Bar
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: hpPct,
              minHeight: 12,
              backgroundColor: Colors.grey.shade900,
              valueColor: AlwaysStoppedAnimation(
                hpPct > 0.3 ? Colors.greenAccent : Colors.redAccent,
              ),
            ),
          ),
          const SizedBox(height: 4),
          // Chakra Bar
          ClipRRect(
            borderRadius: BorderRadius.circular(3),
            child: LinearProgressIndicator(
              value: chakraPct,
              minHeight: 6,
              backgroundColor: Colors.grey.shade900,
              valueColor: const AlwaysStoppedAnimation(Colors.cyan),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSkillBtn(String label, String actionName, Color color) {
    final cd = widget.player.cooldowns[actionName] ?? 0;
    final isReady = cd <= 0;

    return GestureDetector(
      onTap: isReady ? () => widget.player.triggerAttack(actionName, widget.enemy) : null,
      child: Container(
        width: 58,
        height: 58,
        decoration: BoxDecoration(
          color: isReady ? color.withOpacity(0.85) : Colors.grey.shade800,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: Colors.white30),
        ),
        alignment: Alignment.center,
        child: isReady
            ? Text(
                label,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 11),
              )
            : Text(
                '${cd.toStringAsFixed(1)}s',
                style: const TextStyle(color: Colors.amberAccent, fontWeight: FontWeight.bold, fontSize: 13),
              ),
      ),
    );
  }
}

class _ArenaPainter extends CustomPainter {
  final Fighter player;
  final Fighter enemy;
  final double cameraOffsetX;
  final ui.Image? backgroundTile;
  final List<DamageNumber> damageNumbers;

  _ArenaPainter({
    required this.player,
    required this.enemy,
    required this.cameraOffsetX,
    this.backgroundTile,
    required this.damageNumbers,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()..filterQuality = FilterQuality.medium;

    // 1. Draw Battlefield Background
    if (backgroundTile != null) {
      final double tileW = backgroundTile!.width.toDouble();
      final double tileH = backgroundTile!.height.toDouble();
      final double scaleY = size.height / tileH;
      final double scaledTileW = tileW * scaleY;

      double startX = -(cameraOffsetX % scaledTileW);
      while (startX < size.width) {
        canvas.drawImageRect(
          backgroundTile!,
          Rect.fromLTWH(0, 0, tileW, tileH),
          Rect.fromLTWH(startX, 0, scaledTileW, size.height),
          paint,
        );
        startX += scaledTileW;
      }
    } else {
      // Atmospheric fallback battlefield
      canvas.drawRect(
        Rect.fromLTWH(0, 0, size.width, size.height),
        Paint()..color = const Color(0xFF1a2634),
      );
      // Floor arena lane
      canvas.drawRect(
        Rect.fromLTWH(0, size.height * 0.45, size.width, size.height * 0.55),
        Paint()..color = const Color(0xFF283845),
      );
    }

    // 2. Camera Translation for entities
    canvas.save();
    canvas.translate(-cameraOffsetX, 0);

    // Draw Shadows
    final shadowPaint = Paint()..color = Colors.black.withOpacity(0.35);
    canvas.drawOval(
      Rect.fromCenter(center: player.position, width: 60, height: 16),
      shadowPaint,
    );
    canvas.drawOval(
      Rect.fromCenter(center: enemy.position, width: 60, height: 16),
      shadowPaint,
    );

    // Depth Sorting: fighter with higher Y is in front
    if (player.position.dy <= enemy.position.dy) {
      player.draw(canvas, paint);
      enemy.draw(canvas, paint);
    } else {
      enemy.draw(canvas, paint);
      player.draw(canvas, paint);
    }

    // 3. Draw Floating Damage Numbers
    for (final dn in damageNumbers) {
      final textSpan = TextSpan(
        text: '-${dn.damage.toInt()}',
        style: TextStyle(
          color: Colors.redAccent.withOpacity(dn.opacity),
          fontSize: 22,
          fontWeight: FontWeight.w900,
          shadows: [
            Shadow(color: Colors.black.withOpacity(dn.opacity), blurRadius: 4, offset: const Offset(1, 1)),
          ],
        ),
      );
      final tp = TextPainter(text: textSpan, textDirection: TextDirection.ltr);
      tp.layout();
      tp.paint(canvas, Offset(dn.position.dx - tp.width / 2, dn.position.dy + dn.offsetY - 90));
    }

    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _ArenaPainter oldDelegate) => true;
}
