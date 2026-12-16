import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import '../models/sprite_atlas.dart';
import '../models/character_data.dart';

class Fighter {
  final String name;
  final SpriteAtlas atlas;
  final CharacterConfig config;
  final bool isPlayer;

  Offset position;
  bool isFacingRight;
  double hp;
  double maxHp;
  double chakra = 100.0;
  final double maxChakra = 100.0;

  String currentActionName = 'Idle';
  int currentFrameIndex = 0;
  int tickCounter = 0;
  bool isAttacking = false;
  bool isHurt = false;
  bool isDead = false;

  final Map<String, double> cooldowns = {
    'skill01': 0.0,
    'skill02': 0.0,
    'skill03': 0.0,
    'skill04': 0.0,
  };

  // Callback to spawn visual hits or damage numbers
  Function(Offset hitPos, double damage)? onHitLanded;

  Fighter({
    required this.name,
    required this.atlas,
    required this.config,
    required this.position,
    this.isPlayer = false,
    this.isFacingRight = true,
  })  : hp = config.maxHp,
        maxHp = config.maxHp;

  CharacterAction? get currentAction => config.actions[currentActionName] ?? config.actions['Idle'];

  void update(double dt) {
    if (isDead) return;

    // 1. Update cooldown timers
    for (final key in cooldowns.keys.toList()) {
      if (cooldowns[key]! > 0) {
        cooldowns[key] = (cooldowns[key]! - dt).clamp(0.0, 999.0);
      }
    }

    // Passive chakra recharge
    if (chakra < maxChakra) {
      chakra = (chakra + dt * 5).clamp(0.0, maxChakra);
    }

    // 2. Advance animation frame based on XML setDelay ticks
    final action = currentAction;
    if (action == null || action.frameNames.isEmpty) return;

    tickCounter++;
    final int delayTicks = (currentFrameIndex < action.delays.length)
        ? (action.delays[currentFrameIndex] ~/ 2).clamp(2, 60)
        : 5;

    if (tickCounter >= delayTicks) {
      tickCounter = 0;
      currentFrameIndex++;

      if (currentFrameIndex >= action.frameNames.length) {
        // Animation finished
        if (isAttacking || isHurt) {
          isAttacking = false;
          isHurt = false;
          setAction('Idle');
        } else {
          // Loop Idle and Walk
          currentFrameIndex = 0;
        }
      }
    }
  }

  void setAction(String actionName) {
    if (isDead) return;
    if (currentActionName == actionName && !isAttacking) return;

    if (config.actions.containsKey(actionName)) {
      currentActionName = actionName;
    } else if (config.actions.containsKey(actionName.toLowerCase())) {
      currentActionName = actionName.toLowerCase();
    } else {
      currentActionName = 'Idle';
    }

    currentFrameIndex = 0;
    tickCounter = 0;
  }

  bool canUseSkill(String skillName) {
    if (isDead || isHurt || isAttacking) return false;
    final cd = cooldowns[skillName] ?? 0;
    return cd <= 0 && config.actions.containsKey(skillName);
  }

  void triggerAttack(String attackType, Fighter? target) {
    if (isDead || isHurt) return;
    if (isAttacking && currentActionName == attackType) return;

    final action = config.actions[attackType];
    if (action == null) return;

    // Check cooldown
    if (cooldowns.containsKey(attackType) && cooldowns[attackType]! > 0) {
      return;
    }

    isAttacking = true;
    setAction(attackType);

    // Apply cooldown
    if (action.cooldown > 0) {
      cooldowns[attackType] = action.cooldown;
    }

    // Deal damage to target if in range
    if (target != null && !target.isDead) {
      final double dx = (target.position.dx - position.dx).abs();
      final double dy = (target.position.dy - position.dy).abs();

      // Check hit range
      if (dx <= (action.rangeX + 70) && dy <= (action.rangeY + 40)) {
        // Must be facing the enemy
        final bool enemyIsRight = target.position.dx > position.dx;
        if (enemyIsRight == isFacingRight) {
          final double dmg = action.damage > 0 ? action.damage : 180.0;
          target.takeDamage(dmg, action.name.contains('03') || action.name.contains('04'));
          onHitLanded?.call(target.position, dmg);
        }
      }
    }
  }

  void takeDamage(double amount, bool knockDown) {
    if (isDead) return;

    hp = (hp - amount).clamp(0.0, maxHp);
    isAttacking = false;

    if (hp <= 0) {
      isDead = true;
      setAction(config.actions.containsKey('Dead') ? 'Dead' : 'KnockDown');
    } else {
      isHurt = true;
      final String hurtAction = knockDown
          ? (config.actions.containsKey('KnockDown') ? 'KnockDown' : 'Hurt')
          : (config.actions.containsKey('Hurt') ? 'Hurt' : 'Idle');
      setAction(hurtAction);
    }
  }

  void draw(Canvas canvas, Paint paint) {
    final action = currentAction;
    if (action == null || action.frameNames.isEmpty) return;

    final String frameName = action.frameNames[currentFrameIndex % action.frameNames.length];
    final FrameData? frame = atlas.frames[frameName];

    if (frame == null) return;

    canvas.save();

    // Position origin at bottom-center of the character
    canvas.translate(position.dx, position.dy);

    // Flip horizontally if facing left
    if (!isFacingRight) {
      canvas.scale(-1.0, 1.0);
    }

    // Scale to crisp size on PC display (1.5x - 2.0x)
    const double scale = 1.6;
    canvas.scale(scale, scale);

    final double w = frame.rect.width;
    final double h = frame.rect.height;

    // Draw frame centered horizontally, bottom aligned
    final ui.Rect dstRect = ui.Rect.fromLTWH(-w / 2, -h, w, h);

    canvas.drawImageRect(
      atlas.image,
      frame.rect,
      dstRect,
      paint,
    );

    canvas.restore();
  }
}
