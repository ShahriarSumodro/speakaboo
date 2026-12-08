import React from 'react';
import { View } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Row, Txt } from './index';
import { useTheme } from '../theme';

/** The Speakaboo mark: three rising bars (a voice) on an indigo tile. */
export function LogoMark({ size = 36 }: { size?: number }) {
  const bar = size * 0.11;
  return (
    <LinearGradient colors={['#4338CA', '#7B6BFF']} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ width: size, height: size, borderRadius: size * 0.3, alignItems: 'center', justifyContent: 'center', flexDirection: 'row', gap: bar * 0.7 }}>
      {[0.32, 0.55, 0.4, 0.62, 0.28].map((h, i) => (
        <View key={i} style={{ width: bar, height: size * h, borderRadius: bar, backgroundColor: i === 3 ? '#FFD27A' : '#FFFFFF' }} />
      ))}
    </LinearGradient>
  );
}

export function Wordmark({ size = 36 }: { size?: number }) {
  const { c } = useTheme();
  return (
    <Row gap={10}>
      <LogoMark size={size} />
      <Txt v="h2" style={{ color: c.text, letterSpacing: -0.4 }}>Speakaboo</Txt>
    </Row>
  );
}
