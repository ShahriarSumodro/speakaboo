import React from 'react';
import {
  ActivityIndicator,
  Platform,
  Pressable,
  ScrollView,
  StyleProp,
  StyleSheet,
  Text,
  TextInput,
  TextInputProps,
  TextStyle,
  View,
  ViewStyle,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Feather } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { fonts, radius, shadow, space, useLayout, useTheme } from '../theme';

export type IconName = React.ComponentProps<typeof Feather>['name'];

export function Icon({ name, size = 20, color }: { name: IconName; size?: number; color?: string }) {
  const { c } = useTheme();
  return <Feather name={name} size={size} color={color ?? c.textSoft} />;
}

/* ---------- Text ---------- */
type Variant = 'display' | 'h1' | 'h2' | 'title' | 'body' | 'small' | 'label';
const variants: Record<Variant, TextStyle> = {
  display: { fontFamily: fonts.displayBold, fontSize: 38, lineHeight: 44, letterSpacing: -0.6 },
  h1: { fontFamily: fonts.display, fontSize: 28, lineHeight: 34, letterSpacing: -0.3 },
  h2: { fontFamily: fonts.display, fontSize: 21, lineHeight: 27, letterSpacing: -0.2 },
  title: { fontFamily: fonts.semibold, fontSize: 16, lineHeight: 22 },
  body: { fontFamily: fonts.body, fontSize: 15, lineHeight: 23 },
  small: { fontFamily: fonts.body, fontSize: 13, lineHeight: 19 },
  label: { fontFamily: fonts.semibold, fontSize: 11.5, lineHeight: 16, letterSpacing: 1.1, textTransform: 'uppercase' },
};

export function Txt({
  v = 'body',
  soft,
  faint,
  color,
  style,
  children,
  ...rest
}: {
  v?: Variant;
  soft?: boolean;
  faint?: boolean;
  color?: string;
  style?: StyleProp<TextStyle>;
  children?: React.ReactNode;
} & React.ComponentProps<typeof Text>) {
  const { c } = useTheme();
  const col = color ?? (faint ? c.textFaint : soft ? c.textSoft : c.text);
  return (
    <Text {...rest} style={[variants[v], { color: col }, style]}>
      {children}
    </Text>
  );
}

/* ---------- Layout ---------- */
export function Screen({
  children,
  scroll = true,
  maxWidth = 880,
  padded = true,
  style,
  safeTop = false,
  scrollRef,
}: {
  children: React.ReactNode;
  scroll?: boolean;
  maxWidth?: number;
  padded?: boolean;
  style?: StyleProp<ViewStyle>;
  /** Keep content below the phone's status bar / notch (for screens without a navigation header). */
  safeTop?: boolean;
  scrollRef?: React.Ref<any>;
}) {
  const { c } = useTheme();
  const { isWide } = useLayout();
  const insets = useSafeAreaInsets();
  const inner: ViewStyle = {
    width: '100%',
    maxWidth,
    alignSelf: 'center',
    paddingHorizontal: padded ? (isWide ? space.xxl : space.lg) : 0,
    paddingTop: (isWide ? space.xxl : space.lg) + (safeTop ? insets.top : 0),
    paddingBottom: space.huge,
    gap: space.lg,
  };
  if (!scroll) return <View style={[{ flex: 1, backgroundColor: c.bg }, inner, style]}>{children}</View>;
  return (
    <ScrollView
      ref={scrollRef}
      style={{ flex: 1, backgroundColor: c.bg }}
      contentContainerStyle={[inner, style]}
      keyboardShouldPersistTaps="handled"
    >
      {children}
    </ScrollView>
  );
}

export function Row({
  children,
  gap = space.md,
  style,
  wrap,
  align = 'center',
}: {
  children: React.ReactNode;
  gap?: number;
  style?: StyleProp<ViewStyle>;
  wrap?: boolean;
  align?: ViewStyle['alignItems'];
}) {
  return <View style={[{ flexDirection: 'row', alignItems: align, gap, flexWrap: wrap ? 'wrap' : 'nowrap' }, style]}>{children}</View>;
}

export function Stack({ children, gap = space.md, style }: { children: React.ReactNode; gap?: number; style?: StyleProp<ViewStyle> }) {
  return <View style={[{ gap }, style]}>{children}</View>;
}

/* ---------- Card ---------- */
export function Card({
  children,
  onPress,
  tone = 'default',
  style,
  padding = space.lg,
}: {
  children: React.ReactNode;
  onPress?: () => void;
  tone?: 'default' | 'muted' | 'primary' | 'accent' | 'success' | 'danger';
  style?: StyleProp<ViewStyle>;
  padding?: number;
}) {
  const { c, dark } = useTheme();
  const bg = {
    default: c.surface,
    muted: c.surfaceMuted,
    primary: c.primarySoft,
    accent: c.accentSoft,
    success: c.successSoft,
    danger: c.dangerSoft,
  }[tone];
  const base: ViewStyle = {
    backgroundColor: bg,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: tone === 'default' ? c.line : 'transparent',
    padding,
    boxShadow: tone === 'default' ? shadow(dark, 1) : undefined,
  } as ViewStyle;
  if (!onPress) return <View style={[base, style]}>{children}</View>;
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      style={({ pressed, hovered }: any) => [
        base,
        Platform.OS === 'web' && hovered ? ({ boxShadow: shadow(dark, 2), transform: [{ translateY: -1 }] } as ViewStyle) : null,
        pressed ? { opacity: 0.92, transform: [{ scale: 0.99 }] } : null,
        style,
      ]}
    >
      {children}
    </Pressable>
  );
}

/* ---------- Button ---------- */
export function Button({
  label,
  onPress,
  variant = 'primary',
  icon,
  loading,
  disabled,
  full,
  size = 'md',
  style,
}: {
  label: string;
  onPress?: () => void;
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'accent' | 'onDark';
  icon?: IconName;
  loading?: boolean;
  disabled?: boolean;
  full?: boolean;
  size?: 'sm' | 'md' | 'lg';
  style?: StyleProp<ViewStyle>;
}) {
  const { c, dark } = useTheme();
  const off = disabled || loading;
  const h = size === 'sm' ? 38 : size === 'lg' ? 56 : 48;
  const fg = variant === 'primary' || variant === 'danger' || variant === 'onDark' ? '#FFFFFF' : variant === 'accent' ? '#2A1D05' : variant === 'ghost' ? c.primaryText : c.text;
  const content = (
    <Row gap={8} style={{ justifyContent: 'center' }}>
      {loading ? <ActivityIndicator size="small" color={fg} /> : icon ? <Feather name={icon} size={size === 'sm' ? 16 : 18} color={fg} /> : null}
      <Text style={{ fontFamily: fonts.semibold, fontSize: size === 'sm' ? 14 : 15.5, color: fg }}>{label}</Text>
    </Row>
  );
  const press = () => {
    if (off) return;
    if (Platform.OS !== 'web') Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => undefined);
    onPress?.();
  };
  const frame: ViewStyle = {
    height: h,
    borderRadius: radius.md,
    paddingHorizontal: size === 'sm' ? space.lg : space.xl,
    justifyContent: 'center',
    alignSelf: full ? 'stretch' : 'flex-start',
    opacity: off ? 0.5 : 1,
  };
  const solid =
    variant === 'secondary'
      ? { backgroundColor: c.surface, borderWidth: 1, borderColor: c.line }
      : variant === 'danger'
        ? { backgroundColor: c.danger }
        : variant === 'accent'
          ? { backgroundColor: c.accent }
          : variant === 'ghost'
            ? { backgroundColor: 'transparent' }
            : variant === 'onDark'
              ? { backgroundColor: 'rgba(255,255,255,0.14)', borderWidth: 1, borderColor: 'rgba(255,255,255,0.35)' }
              : null;
  return (
    <Pressable
      onPress={press}
      accessibilityRole="button"
      accessibilityState={{ disabled: !!off }}
      style={({ pressed, hovered }: any) => [
        { borderRadius: radius.md },
        full ? { alignSelf: 'stretch' } : { alignSelf: 'flex-start' },
        Platform.OS === 'web' && hovered && !off ? ({ transform: [{ translateY: -1 }], boxShadow: variant === 'primary' ? '0 10px 24px rgba(67,56,202,0.35)' : shadow(dark, 1) } as ViewStyle) : null,
        pressed && !off ? { transform: [{ scale: 0.98 }] } : null,
        style,
      ]}
    >
      {variant === 'primary' ? (
        <LinearGradient colors={[c.primary, c.primaryBright]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={[frame, { alignSelf: 'stretch' }]}>
          {content}
        </LinearGradient>
      ) : (
        <View style={[frame, solid, { alignSelf: 'stretch' }]}>{content}</View>
      )}
    </Pressable>
  );
}

/* ---------- Small pieces ---------- */
export function Badge({ label, tone = 'primary', icon }: { label: string; tone?: 'primary' | 'accent' | 'success' | 'danger' | 'muted'; icon?: IconName }) {
  const { c, dark } = useTheme();
  const map = {
    primary: [c.primarySoft, c.primaryText],
    accent: [c.accentSoft, dark ? c.accent : '#8A5A0B'],
    success: [c.successSoft, c.success],
    danger: [c.dangerSoft, c.danger],
    muted: [c.surfaceMuted, c.textSoft],
  } as any;
  const [bg, fg] = map[tone];
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 5, backgroundColor: bg, paddingHorizontal: 10, paddingVertical: 4, borderRadius: radius.pill, alignSelf: 'flex-start' }}>
      {icon ? <Feather name={icon} size={12} color={fg} /> : null}
      <Text style={{ fontFamily: fonts.semibold, fontSize: 11.5, letterSpacing: 0.4, color: fg }}>{label}</Text>
    </View>
  );
}

export function ProgressBar({ value, height = 8, tone = 'primary' }: { value: number; height?: number; tone?: 'primary' | 'success' | 'accent' | 'light' }) {
  const { c } = useTheme();
  const pct = Math.max(0, Math.min(1, value)) * 100;
  const track = tone === 'light' ? 'rgba(255,255,255,0.22)' : c.surfaceMuted;
  const fill = tone === 'light' ? '#FFFFFF' : tone === 'success' ? c.success : tone === 'accent' ? c.accent : c.primary;
  return (
    <View style={{ height, borderRadius: height, backgroundColor: track, overflow: 'hidden' }}>
      <View style={{ width: `${pct}%`, height: '100%', borderRadius: height, backgroundColor: fill }} />
    </View>
  );
}

export function Chip({ label, selected, onPress, icon }: { label: string; selected?: boolean; onPress?: () => void; icon?: IconName }) {
  const { c } = useTheme();
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityState={{ selected: !!selected }}
      style={({ pressed }) => ({
        flexDirection: 'row',
        alignItems: 'center',
        gap: 6,
        paddingHorizontal: 14,
        paddingVertical: 9,
        borderRadius: radius.pill,
        borderWidth: 1,
        borderColor: selected ? c.primary : c.line,
        backgroundColor: selected ? c.primarySoft : c.surface,
        opacity: pressed ? 0.85 : 1,
      })}
    >
      {icon ? <Feather name={icon} size={14} color={selected ? c.primaryText : c.textSoft} /> : null}
      <Text style={{ fontFamily: fonts.medium, fontSize: 13.5, color: selected ? c.primaryText : c.textSoft }}>{label}</Text>
    </Pressable>
  );
}

export function Input({ label, style, multiline, ...rest }: TextInputProps & { label?: string }) {
  const { c } = useTheme();
  const [focus, setFocus] = React.useState(false);
  return (
    <View style={{ gap: 6 }}>
      {label ? <Txt v="small" soft style={{ fontFamily: fonts.medium }}>{label}</Txt> : null}
      <TextInput
        {...rest}
        multiline={multiline}
        onFocus={(e) => {
          setFocus(true);
          rest.onFocus?.(e);
        }}
        onBlur={(e) => {
          setFocus(false);
          rest.onBlur?.(e);
        }}
        placeholderTextColor={c.textFaint}
        style={[
          {
            fontFamily: fonts.body,
            fontSize: 15.5,
            color: c.text,
            backgroundColor: c.surface,
            borderWidth: 1.5,
            borderColor: focus ? c.primary : c.line,
            borderRadius: radius.md,
            paddingHorizontal: 14,
            paddingVertical: multiline ? 12 : 12,
            minHeight: multiline ? 120 : 48,
            textAlignVertical: multiline ? 'top' : 'center',
          },
          Platform.OS === 'web' ? ({ outlineStyle: 'none' } as any) : null,
          style,
        ]}
      />
    </View>
  );
}

export function Divider() {
  const { c } = useTheme();
  return <View style={{ height: StyleSheet.hairlineWidth, backgroundColor: c.line, alignSelf: 'stretch' }} />;
}

export function SectionTitle({ title, action, onAction }: { title: string; action?: string; onAction?: () => void }) {
  const { c } = useTheme();
  return (
    <Row style={{ justifyContent: 'space-between' }}>
      <Txt v="h2">{title}</Txt>
      {action ? (
        <Pressable onPress={onAction} accessibilityRole="button">
          <Text style={{ fontFamily: fonts.semibold, fontSize: 13.5, color: c.primaryText }}>{action}</Text>
        </Pressable>
      ) : null}
    </Row>
  );
}

export function Loading({ label }: { label?: string }) {
  const { c } = useTheme();
  return (
    <View style={{ padding: space.xxl, alignItems: 'center', gap: 12 }}>
      <ActivityIndicator color={c.primary} />
      {label ? <Txt v="small" soft>{label}</Txt> : null}
    </View>
  );
}

export function ErrorView({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { c } = useTheme();
  const message = error instanceof Error ? error.message : String(error ?? 'Something went wrong.');
  return (
    <Card tone="danger" style={{ gap: space.md }}>
      <Row>
        <Feather name="alert-circle" size={18} color={c.danger} />
        <Txt v="title" color={c.danger}>Something did not work</Txt>
      </Row>
      <Txt v="small" soft>{message}</Txt>
      {onRetry ? <Button label="Try again" variant="secondary" size="sm" icon="refresh-cw" onPress={onRetry} /> : null}
    </Card>
  );
}

export function Empty({ icon = 'inbox', title, message, action, onAction }: { icon?: IconName; title: string; message?: string; action?: string; onAction?: () => void }) {
  const { c } = useTheme();
  return (
    <View style={{ alignItems: 'center', gap: 10, padding: space.xxl }}>
      <View style={{ width: 56, height: 56, borderRadius: 28, backgroundColor: c.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
        <Feather name={icon} size={24} color={c.primaryText} />
      </View>
      <Txt v="h2" style={{ textAlign: 'center' }}>{title}</Txt>
      {message ? <Txt v="small" soft style={{ textAlign: 'center', maxWidth: 360 }}>{message}</Txt> : null}
      {action ? <Button label={action} onPress={onAction} variant="secondary" /> : null}
    </View>
  );
}

/** Round icon tile used on list rows. */
export function IconTile({ name, tone = 'primary', size = 44 }: { name: IconName; tone?: 'primary' | 'accent' | 'success' | 'muted'; size?: number }) {
  const { c, dark } = useTheme();
  const map = {
    primary: [c.primarySoft, c.primaryText],
    accent: [c.accentSoft, dark ? c.accent : '#8A5A0B'],
    success: [c.successSoft, c.success],
    muted: [c.surfaceMuted, c.textSoft],
  } as any;
  const [bg, fg] = map[tone];
  return (
    <View style={{ width: size, height: size, borderRadius: radius.md, backgroundColor: bg, alignItems: 'center', justifyContent: 'center' }}>
      <Feather name={name} size={size * 0.45} color={fg} />
    </View>
  );
}

/** Tappable list row: icon, title, subtitle, chevron. */
export function ListRow({ icon, title, subtitle, onPress, right, tone }: { icon: IconName; title: string; subtitle?: string; onPress?: () => void; right?: React.ReactNode; tone?: 'primary' | 'accent' | 'success' | 'muted' }) {
  const { c } = useTheme();
  return (
    <Card onPress={onPress} padding={space.md}>
      <Row gap={space.md}>
        <IconTile name={icon} tone={tone} />
        <View style={{ flex: 1, gap: 2 }}>
          <Txt v="title">{title}</Txt>
          {subtitle ? <Txt v="small" soft>{subtitle}</Txt> : null}
        </View>
        {right ?? (onPress ? <Feather name="chevron-right" size={20} color={c.textFaint} /> : null)}
      </Row>
    </Card>
  );
}
