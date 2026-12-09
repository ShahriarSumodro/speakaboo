import React from 'react';
import { Platform, Pressable, View } from 'react-native';
import { useRouter } from 'expo-router';
import { LinearGradient } from 'expo-linear-gradient';
import { Feather } from '@expo/vector-icons';
import { useAuth } from '../../src/auth';
import { Stage } from '../../src/avatar/Stage';
import { useAvatar } from '../../src/avatar/useAvatar';
import { Button, Txt } from '../../src/ui';
import { fonts, radius, space, useLayout } from '../../src/theme';

const fmt = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

/** Home: the character is already in the room when you open the app, and the first thing you do is talk. */
export default function Talk() {
  const router = useRouter();
  const { isWide } = useLayout();
  const { profile } = useAuth();
  const a = useAvatar('dr_theo');
  const label = a.recording ? `Listening… ${fmt(a.seconds)}  ·  tap to send` : a.thinking ? `${a.name || 'Theo'} is thinking…` : 'Tap and talk';

  return (
    <View style={{ flex: 1, backgroundColor: '#2B2230' }}>
      <View style={{ flex: 1 }}>
        <Stage director={a.director} />
      </View>

      <View pointerEvents="box-none" style={{ position: 'absolute', top: space.md, left: space.lg, right: space.lg, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <View style={{ backgroundColor: 'rgba(0,0,0,0.38)', borderRadius: radius.pill, paddingHorizontal: 14, paddingVertical: 7 }}>
          <Txt style={{ fontFamily: fonts.semibold, fontSize: 14 }} color="#FFFFFF">{a.name || 'Dr. Theo'}{a.phase === 'offline' ? '  ·  offline' : ''}</Txt>
        </View>
        {profile?.display_name && profile.display_name !== 'Learner' ? (
          <Txt v="small" color="rgba(255,255,255,0.75)">Hi, {profile.display_name}</Txt>
        ) : null}
      </View>

      <LinearGradient pointerEvents="box-none" colors={['rgba(20,14,26,0)', 'rgba(20,14,26,0.88)']} style={{ position: 'absolute', left: 0, right: 0, bottom: 0, paddingTop: 60, paddingHorizontal: space.lg, paddingBottom: space.lg, alignItems: 'center', gap: 12 }}>
        {a.heard ? <Txt v="small" color="rgba(255,255,255,0.65)" style={{ maxWidth: 560, textAlign: 'center' }} numberOfLines={2}>You: {a.heard}</Txt> : null}
        {a.caption ? (
          <View style={{ maxWidth: 560, width: '100%', backgroundColor: 'rgba(255,255,255,0.1)', borderRadius: radius.lg, padding: 14 }}>
            <Txt color="#FFFFFF" style={{ fontSize: isWide ? 18 : 16.5, lineHeight: isWide ? 26 : 24, textAlign: 'center' }}>{a.caption}</Txt>
          </View>
        ) : null}
        {a.error ? <Txt v="small" color="#FF9A9A" style={{ textAlign: 'center' }} numberOfLines={3}>{(a.error as Error).message}</Txt> : null}
        {a.needsTap ? <Button label="Tap to hear Theo" icon="volume-2" variant="accent" onPress={a.resumeSound} /> : null}
        <Pressable
          onPress={a.toggleTalk}
          disabled={a.phase !== 'ready' || a.thinking}
          accessibilityRole="button"
          accessibilityLabel={a.recording ? 'Stop and send' : 'Start talking'}
          style={{ width: 78, height: 78, borderRadius: 39, backgroundColor: a.recording ? '#D94A4A' : '#7C6BFF', alignItems: 'center', justifyContent: 'center', opacity: a.phase !== 'ready' || a.thinking ? 0.5 : 1, boxShadow: a.recording ? '0 0 0 12px rgba(217,74,74,0.25)' : '0 10px 26px rgba(124,107,255,0.5)' } as any}
        >
          <Feather name={a.recording ? 'square' : 'mic'} size={30} color="#fff" />
        </Pressable>
        <Txt v="small" color="rgba(255,255,255,0.8)">{label}</Txt>
        <Pressable onPress={() => router.push('/ielts')} accessibilityRole="button" style={{ flexDirection: 'row', gap: 6, alignItems: 'center', paddingVertical: 6 }}>
          <Feather name="book-open" size={14} color="rgba(255,255,255,0.7)" />
          <Txt v="small" color="rgba(255,255,255,0.7)">Open my IELTS journey</Txt>
        </Pressable>
      </LinearGradient>
    </View>
  );
}
