import 'package:claudian_planner/domain/item.dart';
import 'package:flutter/material.dart';

/// 柔和紫语主题常量。所有色值、圆角、阴影、渐变集中在此，避免散落。
class ClaudianColors {
  const ClaudianColors._();

  static const Color primary = Color(0xFF8B5CF6);
  static const Color primaryLight = Color(0xFFC4B5FD);
  static const Color primaryUltraLight = Color(0xFFF3E8FF);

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

  static const LinearGradient pageHeader = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [Color(0xFFF3E8FF), Color(0xFFFAFAFA)],
    stops: [0.0, 0.4],
  );

  static const LinearGradient primaryButton = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF8B5CF6), Color(0xFFA78BFA)],
  );

  static const LinearGradient farmBackground = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [Color(0xFFDBEAFE), Color(0xFFDCFCE7), Color(0xFFBBF7D0)],
    stops: [0.0, 0.6, 1.0],
  );
}

class ClaudianShadows {
  const ClaudianShadows._();

  static const List<BoxShadow> card = [
    BoxShadow(
      color: Color(0x0F8B5CF6), // primary @ 6%
      blurRadius: 12,
      offset: Offset(0, 2),
    ),
  ];

  static const List<BoxShadow> nav = [
    BoxShadow(
      color: Color(0x1A8B5CF6), // primary @ 10%
      blurRadius: 16,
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
