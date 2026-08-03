import 'package:claudian_planner/domain/item.dart';
import 'package:flutter/material.dart';

/// 主题常量。所有色值、圆角、阴影、渐变集中在此，避免散落。
///
/// taste-skill 4.2 LILA RULE: 避免 AI 默认 violet-500 (#8B5CF6)，
/// 选用更深的 violet-600 (#7C3AED) 作为主色，更有意图、更克制。
class ClaudianColors {
  const ClaudianColors._();

  static const Color primary = Color(0xFF7C3AED);
  static const Color primaryLight = Color(0xFFA78BFA);
  static const Color primaryUltraLight = Color(0xFFEDE9FE);

  static const Color pink = Color(0xFFFBCFE8);
  static const Color green = Color(0xFFBBF7D0);
  static const Color yellow = Color(0xFFFEF3C7);

  static const Color textPrimary = Color(0xFF1F2937);
  static const Color textSecondary = Color(0xFF9CA3AF);
  static const Color background = Color(0xFFFAFAFA);

  // 分区色条
  static const Color todayBar = primary;
  static const Color todoBar = Color(0xFFF472B6);
  static const Color upcomingBar = Color(0xFFA5B4FC);
  static const Color completedBar = Color(0xFF34D399);
}

class ClaudianRadii {
  const ClaudianRadii._();

  static const double card = 16;
  static const double chip = 999;
  static const double icon = 12;
}

class ClaudianGradients {
  const ClaudianGradients._();

  /// 页面标题：taste-skill 4.2 去除 AI 紫色渐变，使用纯色背景。
  static const LinearGradient pageHeader = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [Color(0xFFFAFAFA), Color(0xFFFAFAFA)],
    stops: [0.0, 1.0],
  );

  /// 主按钮：同色相微渐变（violet-600 → violet-500），非通用 AI 多色渐变。
  static const LinearGradient primaryButton = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF7C3AED), Color(0xFF8B5CF6)],
  );

  /// 农场背景：主题性渐变，保留。
  static const LinearGradient farmBackground = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [Color(0xFFDBEAFE), Color(0xFFDCFCE7), Color(0xFFBBF7D0)],
    stops: [0.0, 0.6, 1.0],
  );
}

class ClaudianShadows {
  const ClaudianShadows._();

  /// taste-skill 4.4: 阴影染色至背景色相，去除紫色发光（AI purple glow）。
  static const List<BoxShadow> card = [
    BoxShadow(
      color: Color(0x0D000000), // neutral @ 5%
      blurRadius: 8,
      offset: Offset(0, 2),
    ),
  ];

  static const List<BoxShadow> nav = [
    BoxShadow(
      color: Color(0x14000000), // neutral @ 8%
      blurRadius: 12,
      offset: Offset(0, -2),
    ),
  ];
}

class ClaudianEmojis {
  const ClaudianEmojis._();

  static const Map<ItemType, String> itemTypeEmoji = {
    ItemType.calendar: '🏃‍♀️',
    ItemType.todo: '🛒',
    ItemType.memo: '💡',
  };

  static const Map<int, String> farmStageEmoji = {
    0: '🌰',
    1: '🌱',
    2: '🌿',
    3: '🌸',
    4: '🌻',
  };

  static const Map<int, String> farmStageName = {
    0: '种子',
    1: '小嫩芽',
    2: '小苗',
    3: '花苞',
    4: '向日葵',
  };
}

ThemeData buildClaudianTheme() {
  final base = ColorScheme.fromSeed(seedColor: ClaudianColors.primary);
  final colorScheme = base.copyWith(
    primary: ClaudianColors.primary,
    primaryContainer: ClaudianColors.primaryLight,
    surface: ClaudianColors.background,
  );
  return ThemeData(
    useMaterial3: true,
    colorScheme: colorScheme,
    cardTheme: const CardThemeData(
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(ClaudianRadii.card)),
      ),
    ),
    inputDecorationTheme: const InputDecorationTheme(
      border: OutlineInputBorder(
        borderRadius: BorderRadius.all(Radius.circular(ClaudianRadii.chip)),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.all(Radius.circular(ClaudianRadii.chip)),
        borderSide: BorderSide(color: ClaudianColors.primaryUltraLight),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.all(Radius.circular(ClaudianRadii.chip)),
        borderSide: BorderSide(color: ClaudianColors.primary),
      ),
      outlineBorder: BorderSide(color: ClaudianColors.primaryUltraLight),
    ),
  );
}
