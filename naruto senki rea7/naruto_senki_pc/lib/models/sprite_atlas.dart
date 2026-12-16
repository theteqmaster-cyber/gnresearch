import 'dart:ui' as ui;
import 'package:flutter/services.dart';

class FrameData {
  final ui.Rect rect;
  final bool rotated;
  final ui.Size sourceSize;

  FrameData({
    required this.rect,
    required this.rotated,
    required this.sourceSize,
  });
}

class SpriteAtlas {
  final ui.Image image;
  final Map<String, FrameData> frames;

  SpriteAtlas({required this.image, required this.frames});

  static Future<SpriteAtlas> load({
    required String imagePath,
    required String plistPath,
  }) async {
    // 1. Load image
    final ByteData imgData = await rootBundle.load(imagePath);
    final ui.Codec codec = await ui.instantiateImageCodec(imgData.buffer.asUint8List());
    final ui.FrameInfo fi = await codec.getNextFrame();
    final ui.Image image = fi.image;

    // 2. Load and parse plist text
    final String plistText = await rootBundle.loadString(plistPath);
    final Map<String, FrameData> frames = _parsePlist(plistText);

    return SpriteAtlas(image: image, frames: frames);
  }

  static Map<String, FrameData> _parsePlist(String content) {
    final Map<String, FrameData> map = {};

    // Match each <key>FrameName.png</key><dict>...</dict> block
    final RegExp keyDictRegex = RegExp(
      r'<key>([^<]+\.png)</key>\s*<dict>(.*?)</dict>',
      dotAll: true,
    );

    final matches = keyDictRegex.allMatches(content);
    for (final match in matches) {
      final String frameName = match.group(1)!;
      final String dictBody = match.group(2)!;

      // Parse frame rect: {{x,y},{w,h}}
      final RegExp frameRegex = RegExp(r'<key>frame</key>\s*<string>\{\{(\d+),(\d+)\},\{(\d+),(\d+)\}\}</string>');
      final frameMatch = frameRegex.firstMatch(dictBody);

      if (frameMatch != null) {
        final double x = double.parse(frameMatch.group(1)!);
        final double y = double.parse(frameMatch.group(2)!);
        final double w = double.parse(frameMatch.group(3)!);
        final double h = double.parse(frameMatch.group(4)!);

        final bool rotated = dictBody.contains(RegExp(r'<key>rotated</key>\s*<true/>'));

        // Parse sourceSize: {w, h}
        final RegExp sizeRegex = RegExp(r'<key>sourceSize</key>\s*<string>\{(\d+),(\d+)\}</string>');
        final sizeMatch = sizeRegex.firstMatch(dictBody);
        final double sw = sizeMatch != null ? double.parse(sizeMatch.group(1)!) : w;
        final double sh = sizeMatch != null ? double.parse(sizeMatch.group(2)!) : h;

        map[frameName] = FrameData(
          rect: ui.Rect.fromLTWH(x, y, w, h),
          rotated: rotated,
          sourceSize: ui.Size(sw, sh),
        );
      }
    }

    return map;
  }
}
