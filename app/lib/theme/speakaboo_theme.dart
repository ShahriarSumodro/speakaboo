/// Speakaboo Sticker Pop Design System
///
/// Soft neo-brutalist theme tokens:
/// - Light: #F7F5EE background, #FFFFFF surface, #121116 ink/outline/shadow, #55535C muted
/// - Dark:  #1B1A21 background, #26242E surface, #F7F5EE text, #BAB7C4 muted, #F4F1E8 outline, #000000 shadow
/// - Accents: Orange #E8641C, Lime #D4F03C, Yellow #FFCC3D, Blue #3FC0EA, Black band #121116 / #0C0B10
/// - Typography: Bricolage Grotesque ExtraBold headlines, DM Sans body, Hind Siliguri Bangla fallback
library;

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Theme-aware design tokens accessible via `context.colors` or `SpeakabooTheme.of(context)`.
class SpeakabooColors extends ThemeExtension<SpeakabooColors> {
  // Core surfaces & text
  final Color background;
  final Color surface;
  final Color surfaceWarm;
  final Color textPrimary;
  final Color textSecondary;

  // Neo-brutalist ink, outline, shadow, dot grid, black band
  final Color ink;
  final Color outline;
  final Color shadow;
  final Color dotGrid;
  final Color blackBand;
  final Color onBlackBand;

  // Brand & Sticker Pop Accents
  final Color orange;
  final Color onOrange;
  final Color lime;
  final Color yellow;
  final Color blue;
  final Color onAccent; // #121116 on lime, yellow, blue

  // Semantic & compatibility aliases mapped strictly to Sticker Pop tokens
  final Color primary;
  final Color onPrimary;
  final Color primaryEdge;
  final Color accent;
  final Color coral;
  final Color coralEdge;
  final Color sunny;
  final Color sunnyEdge;
  final Color mint;
  final Color mintEdge;
  final Color sky;
  final Color skyEdge;
  final Color accentText;
  final Color success;
  final Color error;
  final Color warning;

  // Card washes
  final Color pastelPink;
  final Color pastelYellow;
  final Color pastelMint;
  final Color pastelSky;
  final Color pastelLavender;
  final Color cardShadow;
  final Color borderSubtle;

  const SpeakabooColors({
    required this.background,
    required this.surface,
    required this.surfaceWarm,
    required this.textPrimary,
    required this.textSecondary,
    required this.ink,
    required this.outline,
    required this.shadow,
    required this.dotGrid,
    required this.blackBand,
    required this.onBlackBand,
    required this.orange,
    required this.onOrange,
    required this.lime,
    required this.yellow,
    required this.blue,
    required this.onAccent,
    required this.primary,
    required this.onPrimary,
    required this.primaryEdge,
    required this.accent,
    required this.coral,
    required this.coralEdge,
    required this.sunny,
    required this.sunnyEdge,
    required this.mint,
    required this.mintEdge,
    required this.sky,
    required this.skyEdge,
    required this.accentText,
    required this.success,
    required this.error,
    required this.warning,
    required this.pastelPink,
    required this.pastelYellow,
    required this.pastelMint,
    required this.pastelSky,
    required this.pastelLavender,
    required this.cardShadow,
    required this.borderSubtle,
  });

  static const light = SpeakabooColors(
    background: SpeakabooTheme.background,
    surface: SpeakabooTheme.surface,
    surfaceWarm: SpeakabooTheme.surfaceWarm,
    textPrimary: SpeakabooTheme.textPrimary,
    textSecondary: SpeakabooTheme.textSecondary,
    ink: SpeakabooTheme.ink,
    outline: SpeakabooTheme.ink,
    shadow: SpeakabooTheme.ink,
    dotGrid: Color(0x18121116),
    blackBand: SpeakabooTheme.ink,
    onBlackBand: SpeakabooTheme.surface,
    orange: SpeakabooTheme.orange,
    onOrange: Colors.white,
    lime: SpeakabooTheme.lime,
    yellow: SpeakabooTheme.yellow,
    blue: SpeakabooTheme.blue,
    onAccent: SpeakabooTheme.ink,
    primary: SpeakabooTheme.orange,
    onPrimary: Colors.white,
    primaryEdge: SpeakabooTheme.ink,
    accent: SpeakabooTheme.orange,
    coral: SpeakabooTheme.orange,
    coralEdge: SpeakabooTheme.ink,
    sunny: SpeakabooTheme.yellow,
    sunnyEdge: SpeakabooTheme.ink,
    mint: SpeakabooTheme.lime,
    mintEdge: SpeakabooTheme.ink,
    sky: SpeakabooTheme.blue,
    skyEdge: SpeakabooTheme.ink,
    accentText: SpeakabooTheme.ink,
    success: SpeakabooTheme.lime,
    error: SpeakabooTheme.orange,
    warning: SpeakabooTheme.yellow,
    pastelPink: SpeakabooTheme.pastelOrangeWashLight,
    pastelYellow: SpeakabooTheme.pastelYellowWashLight,
    pastelMint: SpeakabooTheme.pastelLimeWashLight,
    pastelSky: SpeakabooTheme.pastelBlueWashLight,
    pastelLavender: SpeakabooTheme.surfaceWarm,
    cardShadow: SpeakabooTheme.ink,
    borderSubtle: SpeakabooTheme.ink,
  );

  static const dark = SpeakabooColors(
    background: SpeakabooTheme.darkBackground,
    surface: SpeakabooTheme.darkSurface,
    surfaceWarm: SpeakabooTheme.darkSurfaceElevated,
    textPrimary: SpeakabooTheme.darkTextPrimary,
    textSecondary: SpeakabooTheme.darkTextSecondary,
    ink: SpeakabooTheme.ink,
    outline: SpeakabooTheme.darkOutline,
    shadow: SpeakabooTheme.darkShadow,
    dotGrid: Color(0x1AF4F1E8),
    blackBand: SpeakabooTheme.darkBlackBand,
    onBlackBand: SpeakabooTheme.darkTextPrimary,
    orange: SpeakabooTheme.orange,
    onOrange: Colors.white,
    lime: SpeakabooTheme.lime,
    yellow: SpeakabooTheme.yellow,
    blue: SpeakabooTheme.blue,
    onAccent: SpeakabooTheme.ink,
    primary: SpeakabooTheme.orange,
    onPrimary: Colors.white,
    primaryEdge: SpeakabooTheme.darkOutline,
    accent: SpeakabooTheme.orange,
    coral: SpeakabooTheme.orange,
    coralEdge: SpeakabooTheme.darkShadow,
    sunny: SpeakabooTheme.yellow,
    sunnyEdge: SpeakabooTheme.darkShadow,
    mint: SpeakabooTheme.lime,
    mintEdge: SpeakabooTheme.darkShadow,
    sky: SpeakabooTheme.blue,
    skyEdge: SpeakabooTheme.darkShadow,
    accentText: SpeakabooTheme.ink,
    success: SpeakabooTheme.lime,
    error: SpeakabooTheme.orange,
    warning: SpeakabooTheme.yellow,
    pastelPink: SpeakabooTheme.pastelOrangeWashDark,
    pastelYellow: SpeakabooTheme.pastelYellowWashDark,
    pastelMint: SpeakabooTheme.pastelLimeWashDark,
    pastelSky: SpeakabooTheme.pastelBlueWashDark,
    pastelLavender: SpeakabooTheme.darkSurfaceElevated,
    cardShadow: SpeakabooTheme.darkShadow,
    borderSubtle: SpeakabooTheme.darkOutline,
  );

  @override
  SpeakabooColors copyWith({
    Color? background,
    Color? surface,
    Color? surfaceWarm,
    Color? textPrimary,
    Color? textSecondary,
    Color? ink,
    Color? outline,
    Color? shadow,
    Color? dotGrid,
    Color? blackBand,
    Color? onBlackBand,
    Color? orange,
    Color? onOrange,
    Color? lime,
    Color? yellow,
    Color? blue,
    Color? onAccent,
  }) {
    return SpeakabooColors(
      background: background ?? this.background,
      surface: surface ?? this.surface,
      surfaceWarm: surfaceWarm ?? this.surfaceWarm,
      textPrimary: textPrimary ?? this.textPrimary,
      textSecondary: textSecondary ?? this.textSecondary,
      ink: ink ?? this.ink,
      outline: outline ?? this.outline,
      shadow: shadow ?? this.shadow,
      dotGrid: dotGrid ?? this.dotGrid,
      blackBand: blackBand ?? this.blackBand,
      onBlackBand: onBlackBand ?? this.onBlackBand,
      orange: orange ?? this.orange,
      onOrange: onOrange ?? this.onOrange,
      lime: lime ?? this.lime,
      yellow: yellow ?? this.yellow,
      blue: blue ?? this.blue,
      onAccent: onAccent ?? this.onAccent,
      primary: orange ?? primary,
      onPrimary: onOrange ?? onPrimary,
      primaryEdge: outline ?? primaryEdge,
      accent: orange ?? accent,
      coral: orange ?? coral,
      coralEdge: shadow ?? coralEdge,
      sunny: yellow ?? sunny,
      sunnyEdge: shadow ?? sunnyEdge,
      mint: lime ?? mint,
      mintEdge: shadow ?? mintEdge,
      sky: blue ?? sky,
      skyEdge: shadow ?? skyEdge,
      accentText: onAccent ?? accentText,
      success: lime ?? success,
      error: orange ?? error,
      warning: yellow ?? warning,
      pastelPink: pastelPink,
      pastelYellow: pastelYellow,
      pastelMint: pastelMint,
      pastelSky: pastelSky,
      pastelLavender: pastelLavender,
      cardShadow: shadow ?? cardShadow,
      borderSubtle: outline ?? borderSubtle,
    );
  }

  @override
  SpeakabooColors lerp(ThemeExtension<SpeakabooColors>? other, double t) {
    if (other is! SpeakabooColors) return this;
    return SpeakabooColors(
      background: Color.lerp(background, other.background, t) ?? background,
      surface: Color.lerp(surface, other.surface, t) ?? surface,
      surfaceWarm: Color.lerp(surfaceWarm, other.surfaceWarm, t) ?? surfaceWarm,
      textPrimary: Color.lerp(textPrimary, other.textPrimary, t) ?? textPrimary,
      textSecondary: Color.lerp(textSecondary, other.textSecondary, t) ?? textSecondary,
      ink: Color.lerp(ink, other.ink, t) ?? ink,
      outline: Color.lerp(outline, other.outline, t) ?? outline,
      shadow: Color.lerp(shadow, other.shadow, t) ?? shadow,
      dotGrid: Color.lerp(dotGrid, other.dotGrid, t) ?? dotGrid,
      blackBand: Color.lerp(blackBand, other.blackBand, t) ?? blackBand,
      onBlackBand: Color.lerp(onBlackBand, other.onBlackBand, t) ?? onBlackBand,
      orange: Color.lerp(orange, other.orange, t) ?? orange,
      onOrange: Color.lerp(onOrange, other.onOrange, t) ?? onOrange,
      lime: Color.lerp(lime, other.lime, t) ?? lime,
      yellow: Color.lerp(yellow, other.yellow, t) ?? yellow,
      blue: Color.lerp(blue, other.blue, t) ?? blue,
      onAccent: Color.lerp(onAccent, other.onAccent, t) ?? onAccent,
      primary: Color.lerp(primary, other.primary, t) ?? primary,
      onPrimary: Color.lerp(onPrimary, other.onPrimary, t) ?? onPrimary,
      primaryEdge: Color.lerp(primaryEdge, other.primaryEdge, t) ?? primaryEdge,
      accent: Color.lerp(accent, other.accent, t) ?? accent,
      coral: Color.lerp(coral, other.coral, t) ?? coral,
      coralEdge: Color.lerp(coralEdge, other.coralEdge, t) ?? coralEdge,
      sunny: Color.lerp(sunny, other.sunny, t) ?? sunny,
      sunnyEdge: Color.lerp(sunnyEdge, other.sunnyEdge, t) ?? sunnyEdge,
      mint: Color.lerp(mint, other.mint, t) ?? mint,
      mintEdge: Color.lerp(mintEdge, other.mintEdge, t) ?? mintEdge,
      sky: Color.lerp(sky, other.sky, t) ?? sky,
      skyEdge: Color.lerp(skyEdge, other.skyEdge, t) ?? skyEdge,
      accentText: Color.lerp(accentText, other.accentText, t) ?? accentText,
      success: Color.lerp(success, other.success, t) ?? success,
      error: Color.lerp(error, other.error, t) ?? error,
      warning: Color.lerp(warning, other.warning, t) ?? warning,
      pastelPink: Color.lerp(pastelPink, other.pastelPink, t) ?? pastelPink,
      pastelYellow: Color.lerp(pastelYellow, other.pastelYellow, t) ?? pastelYellow,
      pastelMint: Color.lerp(pastelMint, other.pastelMint, t) ?? pastelMint,
      pastelSky: Color.lerp(pastelSky, other.pastelSky, t) ?? pastelSky,
      pastelLavender: Color.lerp(pastelLavender, other.pastelLavender, t) ?? pastelLavender,
      cardShadow: Color.lerp(cardShadow, other.cardShadow, t) ?? cardShadow,
      borderSubtle: Color.lerp(borderSubtle, other.borderSubtle, t) ?? borderSubtle,
    );
  }
}

class SpeakabooTheme {
  SpeakabooTheme._();

  // === Light Palette ===
  static const Color background = Color(0xFFF7F5EE);
  static const Color surface = Color(0xFFFFFFFF);
  static const Color surfaceWarm = Color(0xFFEFECE2);
  static const Color ink = Color(0xFF121116);
  static const Color textPrimary = ink;
  static const Color textSecondary = Color(0xFF55535C);

  // === Dark Palette ===
  static const Color darkBackground = Color(0xFF1B1A21);
  static const Color darkSurface = Color(0xFF26242E);
  static const Color darkSurfaceElevated = Color(0xFF312E3B);
  static const Color darkTextPrimary = Color(0xFFF7F5EE);
  static const Color darkTextSecondary = Color(0xFFBAB7C4);
  static const Color darkOutline = Color(0xFFF4F1E8);
  static const Color darkShadow = Color(0xFF000000);
  static const Color darkBlackBand = Color(0xFF0C0B10);

  // === Sticker Pop Accents ===
  static const Color orange = Color(0xFFE8641C);
  static const Color lime = Color(0xFFD4F03C);
  static const Color yellow = Color(0xFFFFCC3D);
  static const Color blue = Color(0xFF3FC0EA);

  // Soft washes derived from Sticker Pop accents for secondary cards
  static const Color pastelOrangeWashLight = Color(0xFFFFEDE2);
  static const Color pastelYellowWashLight = Color(0xFFFFF5D6);
  static const Color pastelLimeWashLight = Color(0xFFF3FBCE);
  static const Color pastelBlueWashLight = Color(0xFFE3F7FD);

  static const Color pastelOrangeWashDark = Color(0xFF38241C);
  static const Color pastelYellowWashDark = Color(0xFF352D18);
  static const Color pastelLimeWashDark = Color(0xFF29311A);
  static const Color pastelBlueWashDark = Color(0xFF1B2E38);

  // Backward-compatible static aliases
  static const Color primary = orange;
  static const Color primaryEdge = ink;
  static const Color darkPrimary = orange;
  static const Color darkPrimaryEdge = darkShadow;
  static const Color accent = orange;
  static const Color darkAccent = orange;
  static const Color coral = orange;
  static const Color coralEdge = ink;
  static const Color sunny = yellow;
  static const Color sunnyEdge = ink;
  static const Color mint = lime;
  static const Color mintEdge = ink;
  static const Color sky = blue;
  static const Color skyEdge = ink;
  static const Color success = lime;
  static const Color error = orange;
  static const Color warning = yellow;

  // === Typography Scale (40 / 28 / 20 / 16 / 13) ===
  static const double heroSize = 40.0;
  static const double displaySize = 40.0;
  static const double titleSize = 28.0;
  static const double headingSize = 28.0;
  static const double sectionSize = 20.0;
  static const double subheadingSize = 20.0;
  static const double baseFontSize = 16.0;
  static const double captionSize = 13.0;
  static const double smallSize = 13.0;
  static const double labelSize = 13.0;

  // === Spacing (4, 8, 12, 16, 24, 32; screen padding 20) ===
  static const double spacingXs = 4.0;
  static const double spacingSm = 8.0;
  static const double spacing12 = 12.0;
  static const double spacingMd = 16.0;
  static const double screenPadding = 20.0;
  static const double spacingLg = 24.0;
  static const double spacingXl = 32.0;
  static const double spacingXxl = 48.0;

  // === Shape, Outline & Neo-Brutalist Shadow ===
  static const double outlineWidth = 2.0;
  static const Offset shadowOffset = Offset(4.0, 5.0);
  static const double radiusSm = 14.0;
  static const double radiusMd = 22.0;
  static const double radiusCard = 22.0;
  static const double radiusStage = 32.0;
  static const double radiusLg = 32.0;
  static const double radiusFull = 999.0;
  static const double buttonHeight = 56.0;
  static const double buttonEdgeDepth = 5.0;
  static const double minTapTarget = 48.0;

  /// Quick helper to get theme-aware colors from current context.
  static SpeakabooColors of(BuildContext context) {
    return Theme.of(context).extension<SpeakabooColors>() ??
        (Theme.of(context).brightness == Brightness.dark
            ? SpeakabooColors.dark
            : SpeakabooColors.light);
  }

  /// Display headline style using Bricolage Grotesque ExtraBold + Hind Siliguri fallback.
  static TextStyle displayStyle({
    required Color color,
    double size = titleSize,
    FontWeight weight = FontWeight.w800,
    double height = 1.05,
  }) {
    final base = GoogleFonts.bricolageGrotesque(
      fontSize: size,
      fontWeight: weight,
      color: color,
      height: height,
    );
    final banglaFamily = GoogleFonts.hindSiliguri().fontFamily;
    return base.copyWith(
      fontFamilyFallback: [if (banglaFamily != null) banglaFamily],
    );
  }

  /// Body text style using DM Sans + Hind Siliguri fallback for Bangla.
  static TextStyle bodyStyle({
    required Color color,
    double size = baseFontSize,
    FontWeight weight = FontWeight.w500,
    double height = 1.5,
  }) {
    final base = GoogleFonts.dmSans(
      fontSize: size,
      fontWeight: weight,
      color: color,
      height: height,
    );
    final banglaFamily = GoogleFonts.hindSiliguri().fontFamily;
    return base.copyWith(
      fontFamilyFallback: [if (banglaFamily != null) banglaFamily],
    );
  }

  static TextTheme _buildTextTheme(Color primaryColor, Color secondaryColor) {
    final banglaFamily = GoogleFonts.hindSiliguri().fontFamily;
    final fallback = [if (banglaFamily != null) banglaFamily];
    final bodyTheme = GoogleFonts.dmSansTextTheme();

    return bodyTheme.copyWith(
      displayLarge: GoogleFonts.bricolageGrotesque(
        fontSize: heroSize,
        fontWeight: FontWeight.w800,
        color: primaryColor,
        height: 1.05,
      ).copyWith(fontFamilyFallback: fallback),
      displaySmall: GoogleFonts.bricolageGrotesque(
        fontSize: titleSize,
        fontWeight: FontWeight.w800,
        color: primaryColor,
        height: 1.05,
      ).copyWith(fontFamilyFallback: fallback),
      headlineMedium: GoogleFonts.bricolageGrotesque(
        fontSize: titleSize,
        fontWeight: FontWeight.w800,
        color: primaryColor,
        height: 1.05,
      ).copyWith(fontFamilyFallback: fallback),
      titleMedium: GoogleFonts.bricolageGrotesque(
        fontSize: sectionSize,
        fontWeight: FontWeight.w800,
        color: primaryColor,
        height: 1.15,
      ).copyWith(fontFamilyFallback: fallback),
      bodyLarge: GoogleFonts.dmSans(
        fontSize: baseFontSize,
        fontWeight: FontWeight.w500,
        color: primaryColor,
        height: 1.5,
      ).copyWith(fontFamilyFallback: fallback),
      bodyMedium: GoogleFonts.dmSans(
        fontSize: baseFontSize,
        fontWeight: FontWeight.w500,
        color: primaryColor,
        height: 1.5,
      ).copyWith(fontFamilyFallback: fallback),
      bodySmall: GoogleFonts.dmSans(
        fontSize: labelSize,
        fontWeight: FontWeight.w500,
        color: secondaryColor,
        height: 1.4,
      ).copyWith(fontFamilyFallback: fallback),
      labelLarge: GoogleFonts.dmSans(
        fontSize: baseFontSize,
        fontWeight: FontWeight.w700,
        color: primaryColor,
      ).copyWith(fontFamilyFallback: fallback),
      labelSmall: GoogleFonts.dmSans(
        fontSize: labelSize,
        fontWeight: FontWeight.w700,
        color: secondaryColor,
      ).copyWith(fontFamilyFallback: fallback),
    );
  }

  static ThemeData get theme => ThemeData(
        useMaterial3: true,
        brightness: Brightness.light,
        colorScheme: const ColorScheme.light(
          surface: surface,
          surfaceContainerHighest: surfaceWarm,
          primary: orange,
          onPrimary: Colors.white,
          secondary: lime,
          onSecondary: ink,
          onSurface: textPrimary,
          error: orange,
          onError: Colors.white,
        ),
        scaffoldBackgroundColor: background,
        extensions: const [SpeakabooColors.light],
        textTheme: _buildTextTheme(textPrimary, textSecondary),
        appBarTheme: AppBarTheme(
          backgroundColor: background,
          foregroundColor: textPrimary,
          elevation: 0,
          scrolledUnderElevation: 0,
          titleTextStyle: displayStyle(color: textPrimary, size: sectionSize),
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            backgroundColor: orange,
            foregroundColor: Colors.white,
            minimumSize: const Size(minTapTarget, buttonHeight),
            shape: const StadiumBorder(
              side: BorderSide(color: ink, width: outlineWidth),
            ),
            textStyle: displayStyle(color: Colors.white, size: 19.0),
          ),
        ),
        cardTheme: CardThemeData(
          color: surface,
          elevation: 0,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(radiusCard),
            side: const BorderSide(color: ink, width: outlineWidth),
          ),
        ),
        dialogTheme: DialogThemeData(
          backgroundColor: surface,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(radiusCard),
            side: const BorderSide(color: ink, width: outlineWidth),
          ),
          titleTextStyle: displayStyle(color: textPrimary, size: sectionSize),
          contentTextStyle: bodyStyle(color: textPrimary, size: baseFontSize),
        ),
        bottomSheetTheme: const BottomSheetThemeData(
          backgroundColor: surface,
          modalBackgroundColor: surface,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.vertical(top: Radius.circular(radiusCard)),
          ),
        ),
      );

  static ThemeData get darkTheme => ThemeData(
        useMaterial3: true,
        brightness: Brightness.dark,
        colorScheme: const ColorScheme.dark(
          surface: darkSurface,
          surfaceContainerHighest: darkSurfaceElevated,
          primary: orange,
          onPrimary: Colors.white,
          secondary: lime,
          onSecondary: ink,
          onSurface: darkTextPrimary,
          error: orange,
          onError: Colors.white,
        ),
        scaffoldBackgroundColor: darkBackground,
        extensions: const [SpeakabooColors.dark],
        textTheme: _buildTextTheme(darkTextPrimary, darkTextSecondary),
        appBarTheme: AppBarTheme(
          backgroundColor: darkBackground,
          foregroundColor: darkTextPrimary,
          elevation: 0,
          scrolledUnderElevation: 0,
          titleTextStyle: displayStyle(color: darkTextPrimary, size: sectionSize),
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            backgroundColor: orange,
            foregroundColor: Colors.white,
            minimumSize: const Size(minTapTarget, buttonHeight),
            shape: const StadiumBorder(
              side: BorderSide(color: darkOutline, width: outlineWidth),
            ),
            textStyle: displayStyle(color: Colors.white, size: 19.0),
          ),
        ),
        cardTheme: CardThemeData(
          color: darkSurface,
          elevation: 0,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(radiusCard),
            side: const BorderSide(color: darkOutline, width: outlineWidth),
          ),
        ),
        dialogTheme: DialogThemeData(
          backgroundColor: darkSurface,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(radiusCard),
            side: const BorderSide(color: darkOutline, width: outlineWidth),
          ),
          titleTextStyle: displayStyle(color: darkTextPrimary, size: sectionSize),
          contentTextStyle: bodyStyle(color: darkTextPrimary, size: baseFontSize),
        ),
        bottomSheetTheme: const BottomSheetThemeData(
          backgroundColor: darkSurface,
          modalBackgroundColor: darkSurface,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.vertical(top: Radius.circular(radiusCard)),
          ),
        ),
      );
}

/// Convenience context extensions.
extension BuildContextThemeExtension on BuildContext {
  SpeakabooColors get colors => SpeakabooTheme.of(this);
  bool get isDarkMode => Theme.of(this).brightness == Brightness.dark;
}
