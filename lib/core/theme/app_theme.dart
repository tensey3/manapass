import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

abstract final class AppColors {
  // メインの色は、設定（見た目）で選んだテーマカラーに変わる。app.dart が usePrimary で入れる。
  static Color _primary = const Color(0xFF3B9BFF);
  static Color get primary => _primary;
  static Color get primaryGlow => _primary.withValues(alpha: 0.35);
  static Color get menuSelectedBg => Color.alphaBlend(_primary.withValues(alpha: 0.11), Colors.white);
  static Color get menuSelectedBorder => Color.alphaBlend(_primary.withValues(alpha: 0.45), Colors.white);
  // 薄い背景の上でも読めるように、メインの色を暗くした文字色
  static Color get menuSelectedText {
    final hsl = HSLColor.fromColor(_primary);
    return hsl.withLightness((hsl.lightness * 0.7).clamp(0.0, 1.0)).toColor();
  }

  static void usePrimary(Color color) => _primary = color;

  static const success = Color(0xFF3CBE4B);
  static const track = Color(0xFFE3E6EE);
  static const textStrong = Color(0xFF1F2A44);
  static const textMuted = Color(0xFF8A93A6);
  static const cardShadow = Color(0x14000000);
}

abstract final class AppTheme {
  static ThemeData get light {
    final base = ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(seedColor: AppColors.primary, primary: AppColors.primary),
      scaffoldBackgroundColor: Colors.white,
    );
    return base.copyWith(
      textTheme: GoogleFonts.zenMaruGothicTextTheme(base.textTheme).apply(
        bodyColor: AppColors.textStrong,
        displayColor: AppColors.textStrong,
      ),
    );
  }
}
