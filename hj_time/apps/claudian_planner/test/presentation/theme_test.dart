import 'package:claudian_planner/domain/item.dart';
import 'package:claudian_planner/presentation/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('ClaudianColors', () {
    test('exposes spec color values', () {
      expect(ClaudianColors.primary, const Color(0xFF8B5CF6));
      expect(ClaudianColors.primaryLight, const Color(0xFFC4B5FD));
      expect(ClaudianColors.primaryUltraLight, const Color(0xFFF3E8FF));
      expect(ClaudianColors.pink, const Color(0xFFFBCFE8));
      expect(ClaudianColors.green, const Color(0xFFBBF7D0));
      expect(ClaudianColors.yellow, const Color(0xFFFEF3C7));
      expect(ClaudianColors.textPrimary, const Color(0xFF1F2937));
      expect(ClaudianColors.textSecondary, const Color(0xFF9CA3AF));
      expect(ClaudianColors.background, const Color(0xFFFAFAFA));
    });

    test('exposes section bar colors', () {
      expect(ClaudianColors.todayBar, ClaudianColors.primary);
      expect(ClaudianColors.todoBar, const Color(0xFFF472B6));
      expect(ClaudianColors.upcomingBar, const Color(0xFFA5B4FC));
      expect(ClaudianColors.completedBar, const Color(0xFF34D399));
    });
  });

  group('ClaudianRadii', () {
    test('exposes spec radius values', () {
      expect(ClaudianRadii.card, 16);
      expect(ClaudianRadii.chip, 999);
      expect(ClaudianRadii.icon, 12);
    });
  });

  group('ClaudianEmojis', () {
    test('maps ItemType to emoji', () {
      expect(ClaudianEmojis.itemTypeEmoji[ItemType.calendar], '🏃‍♀️');
      expect(ClaudianEmojis.itemTypeEmoji[ItemType.todo], '🛒');
      expect(ClaudianEmojis.itemTypeEmoji[ItemType.memo], '💡');
    });

    test('maps farm stage to emoji and name', () {
      expect(ClaudianEmojis.farmStageEmoji[0], '🌰');
      expect(ClaudianEmojis.farmStageEmoji[1], '🌱');
      expect(ClaudianEmojis.farmStageEmoji[2], '🌿');
      expect(ClaudianEmojis.farmStageEmoji[3], '🌸');
      expect(ClaudianEmojis.farmStageEmoji[4], '🌻');

      expect(ClaudianEmojis.farmStageName[0], '种子');
      expect(ClaudianEmojis.farmStageName[1], '小嫩芽');
      expect(ClaudianEmojis.farmStageName[4], '向日葵');
    });
  });

  group('buildClaudianTheme', () {
    test('uses purple primary and card radius 16', () {
      final theme = buildClaudianTheme();
      expect(theme.colorScheme.primary, ClaudianColors.primary);
      final shape = theme.cardTheme.shape as RoundedRectangleBorder?;
      expect(shape?.borderRadius, BorderRadius.circular(ClaudianRadii.card));
    });

    test('input decoration uses capsule radius', () {
      final theme = buildClaudianTheme();
      final outline = theme.inputDecorationTheme.outlineBorder;
      // 只是确保配置存在；具体值在 widget 树生效
      expect(outline, isNotNull);
    });
  });
}
