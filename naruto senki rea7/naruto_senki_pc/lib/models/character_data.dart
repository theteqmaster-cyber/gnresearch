import 'package:flutter/services.dart';

class CharacterAction {
  final String name;
  final List<String> frameNames;
  final List<int> delays;
  final double damage;
  final double cooldown;
  final double rangeX;
  final double rangeY;

  CharacterAction({
    required this.name,
    required this.frameNames,
    required this.delays,
    this.damage = 0,
    this.cooldown = 0,
    this.rangeX = 40,
    this.rangeY = 40,
  });
}

class CharacterConfig {
  final String name;
  final double maxHp;
  final Map<String, CharacterAction> actions;

  CharacterConfig({
    required this.name,
    required this.maxHp,
    required this.actions,
  });

  static Future<CharacterConfig> load(String xmlPath, String characterName) async {
    final String xmlString = await rootBundle.loadString(xmlPath);
    return _parseXml(xmlString, characterName);
  }

  static CharacterConfig _parseXml(String content, String characterName) {
    double baseHp = 6000.0;
    final Map<String, CharacterAction> actions = {};

    // Match each <action value="...">...</action>
    final RegExp actionRegex = RegExp(r'<action\s+value="([^"]+)">([\s\S]*?)</action>');
    final matches = actionRegex.allMatches(content);

    for (final match in matches) {
      final String actionName = match.group(1)!;
      final String actionBody = match.group(2)!;

      // Extract attackValue, coldDown, attackRangeX, attackRangeY
      final attackValMatch = RegExp(r'<dateName\s+type="attackValue">(\d+)</dateName>').firstMatch(actionBody);
      final double attackVal = attackValMatch != null ? double.parse(attackValMatch.group(1)!) : 0.0;

      final coldMatch = RegExp(r'<coldName\s+type="coldDown">(\d+)</coldName>').firstMatch(actionBody);
      final double coldDown = coldMatch != null ? double.parse(coldMatch.group(1)!) : 0.0;

      final rxMatch = RegExp(r'<dateName\s+type="attackRangeX">(\d+)</dateName>').firstMatch(actionBody);
      final double rangeX = rxMatch != null ? double.parse(rxMatch.group(1)!) : 50.0;

      final ryMatch = RegExp(r'<dateName\s+type="attackRangeY">(\d+)</dateName>').firstMatch(actionBody);
      final double rangeY = ryMatch != null ? double.parse(ryMatch.group(1)!) : 50.0;

      if (actionName.toLowerCase() == 'idle' && attackVal > 0) {
        baseHp = attackVal;
      }

      // Extract frameName and setDelay pairs
      final List<String> frames = [];
      final List<int> delays = [];

      final frameMatches = RegExp(r'<frameName>([^<]+)</frameName>').allMatches(actionBody).toList();
      final delayMatches = RegExp(r'<eventName\s+type="setDelay">(\d+)</eventName>').allMatches(actionBody).toList();

      for (int i = 0; i < frameMatches.length; i++) {
        frames.add(frameMatches[i].group(1)!);
        if (i < delayMatches.length) {
          delays.add(int.parse(delayMatches[i].group(1)!));
        } else {
          delays.add(10); // default delay ticks
        }
      }

      if (frames.isNotEmpty) {
        actions[actionName] = CharacterAction(
          name: actionName,
          frameNames: frames,
          delays: delays,
          damage: attackVal,
          cooldown: coldDown,
          rangeX: rangeX,
          rangeY: rangeY,
        );
      }
    }

    return CharacterConfig(
      name: characterName,
      maxHp: baseHp > 0 ? baseHp : 6000.0,
      actions: actions,
    );
  }
}
