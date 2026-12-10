import React from 'react';
import { Pressable, Switch, View } from 'react-native';
import { useRouter } from 'expo-router';
import { LinearGradient } from 'expo-linear-gradient';
import { Feather } from '@expo/vector-icons';
import { useAuth } from '../../src/auth';
import { api } from '../../src/api';
import { AvatarStage, AvatarStyle } from '../../src/avatar/AvatarStage';
import { useAsync } from '../../src/lib/useAsync';
import { useSelectedCharacter } from '../../src/lib/character';
import { useAvatar } from '../../src/avatar/useAvatar';
import { Button, Txt } from '../../src/ui';
import { fonts, radius, space, useLayout } from '../../src/theme';

/** Home: the character is already in the room when you open the app. Tap once and just talk, hands-free. */
export default function TalkRoute() {
  const id = useSelectedCharacter();
  return <Talk key={id} characterId={id} />; // a fresh scene and timeline for each character
}

function Talk({ characterId }: { characterId: string }) {
  const router = useRouter();
  const { isWide } = useLayout();
  const { profile } = useAuth();
  const a = useAvatar(characterId);
  const chars = useAsync(() => api.characters(), []);
  const info = chars.data?.find((c: any) => c.id === characterId);
  const style: AvatarStyle = (info?.avatar_style as AvatarStyle) ?? (characterId === 'dr_theo' ? 'toy_cowboy' : characterId === 'zappo' ? 'pixel_block' : 'none');
  const ready = a.phase === 'ready';

  const status = !a.active
    ? a.wakeOn ? (a.userSpeaking ? 'Listening for a name…' : 'Say "Dusty" or "Zappo" to start talking') : 'Tap once, then just talk. A pause is your turn.'
    : a.muted ? 'Muted. Tap the mic to talk again.'
    : a.thinking ? `${a.name || 'Dusty'} is thinking…`
    : a.speaking ? 'Tap the screen to interrupt'
    : a.userSpeaking ? 'Listening…'
    : 'Go ahead, I am listening';

  const ring = a.active && !a.muted && !a.speaking && !a.thinking ? 1 + a.level * 0.35 : 1;
  const color = !a.active ? '#7C6BFF' : a.muted ? '#6B6478' : a.userSpeaking ? '#2FB67C' : a.speaking || a.thinking ? '#7C6BFF' : '#7C6BFF';

  return (
    <View style={{ flex: 1, backgroundColor: '#2B2230' }}>
      <Pressable style={{ flex: 1 }} onPress={a.active && a.speaking ? a.interrupt : undefined} accessibilityRole="button" accessibilityLabel={a.active && a.speaking ? 'Interrupt, stop the character talking' : `${a.name || 'The character'} on screen`}>
        <AvatarStage style={style} director={a.director} name={a.name || info?.name || ''} />
      </Pressable>

      <View pointerEvents="box-none" style={{ position: 'absolute', top: space.md, left: space.lg, right: space.lg, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <View style={{ backgroundColor: 'rgba(0,0,0,0.38)', borderRadius: radius.pill, paddingHorizontal: 14, paddingVertical: 7 }}>
          <Txt style={{ fontFamily: fonts.semibold, fontSize: 14 }} color="#FFFFFF">{a.name || info?.name || ''}{a.phase === 'offline' ? '  ·  offline' : ''}</Txt>
        </View>
        {profile?.display_name && profile.display_name !== 'Learner' ? <Txt v="small" color="rgba(255,255,255,0.75)">Hi, {profile.display_name}</Txt> : null}
      </View>

      <LinearGradient pointerEvents="box-none" colors={['rgba(20,14,26,0)', 'rgba(20,14,26,0.88)']} style={{ position: 'absolute', left: 0, right: 0, bottom: 0, paddingTop: 60, paddingHorizontal: space.lg, paddingBottom: space.lg, alignItems: 'center', gap: 12 }}>
        {a.heard ? <Txt v="small" color="rgba(255,255,255,0.65)" style={{ maxWidth: 560, textAlign: 'center' }} numberOfLines={2}>You: {a.heard}</Txt> : null}
        {a.caption ? (
          <View pointerEvents="none" style={{ maxWidth: 560, width: '100%', backgroundColor: 'rgba(255,255,255,0.1)', borderRadius: radius.lg, padding: 14 }}>
            <Txt color="#FFFFFF" style={{ fontSize: isWide ? 18 : 16.5, lineHeight: isWide ? 26 : 24, textAlign: 'center' }}>{a.caption}</Txt>
          </View>
        ) : null}
        {a.error ? <Txt v="small" color="#FF9A9A" style={{ textAlign: 'center' }} numberOfLines={3}>{(a.error as Error).message}</Txt> : null}
        {a.phoneVoice ? <Txt v="small" color="rgba(255,255,255,0.65)" style={{ textAlign: 'center' }}>The free character voice has run out for now, so your phone's voice is speaking.</Txt> : null}
        {a.needsTap && !a.active ? <Button label="Tap to hear Dusty" icon="volume-2" variant="accent" onPress={a.resumeSound} /> : null}

        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 22 }}>
          {a.active ? (
            <Pressable onPress={a.toggleMute} accessibilityRole="button" accessibilityLabel={a.muted ? 'Unmute' : 'Mute'} style={{ width: 52, height: 52, borderRadius: 26, backgroundColor: 'rgba(255,255,255,0.14)', alignItems: 'center', justifyContent: 'center' }}>
              <Feather name={a.muted ? 'mic-off' : 'mic'} size={22} color="#fff" />
            </Pressable>
          ) : <View style={{ width: 52 }} />}
          <Pressable
            onPress={a.active ? (a.speaking ? a.interrupt : a.endConversation) : a.startConversation}
            disabled={!ready}
            accessibilityRole="button"
            accessibilityLabel={a.active ? 'End conversation' : 'Start talking'}
            style={{ width: 78, height: 78, borderRadius: 39, backgroundColor: color, alignItems: 'center', justifyContent: 'center', opacity: ready ? 1 : 0.5, transform: [{ scale: ring }], boxShadow: a.active ? `0 0 0 ${8 + a.level * 14}px rgba(124,107,255,0.22)` : '0 10px 26px rgba(124,107,255,0.5)' } as any}
          >
            <Feather name={a.active ? (a.speaking ? 'pause' : 'phone-off') : 'mic'} size={30} color="#fff" />
          </Pressable>
          <View style={{ width: 52 }} />
        </View>
        <Txt v="small" color="rgba(255,255,255,0.85)" style={{ textAlign: 'center' }}>{status}</Txt>
        {!a.active || a.wakeOn ? (
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: 'rgba(255,255,255,0.1)', borderRadius: radius.pill, paddingLeft: 14, paddingRight: 8, paddingVertical: 4 }}>
            <Feather name="radio" size={14} color="rgba(255,255,255,0.8)" />
            <Txt v="small" color="rgba(255,255,255,0.9)">Wake by name</Txt>
            <Switch value={a.wakeOn} onValueChange={a.setWakeEnabled} disabled={!ready} />
          </View>
        ) : null}
        {a.wakeOn && !a.active ? <Txt v="small" color="rgba(255,255,255,0.55)" style={{ textAlign: 'center', maxWidth: 420 }}>Listens only while this screen is open. Short clips are sent to our server to hear the name, and nothing is saved.</Txt> : null}
        {!a.active && !(profile && ['everyday', 'school', 'job', 'company'].includes(profile.goal)) ? (
          <Pressable onPress={() => router.push('/ielts')} accessibilityRole="button" style={{ flexDirection: 'row', gap: 6, alignItems: 'center', paddingVertical: 6 }}>
            <Feather name="book-open" size={14} color="rgba(255,255,255,0.7)" />
            <Txt v="small" color="rgba(255,255,255,0.7)">Open my IELTS journey</Txt>
          </Pressable>
        ) : null}
      </LinearGradient>
    </View>
  );
}
