import React from 'react';
import { View } from 'react-native';
import { useRouter } from 'expo-router';
import { api } from '../../src/api';
import { selectCharacter, useSelectedCharacter } from '../../src/lib/character';
import { useAsync } from '../../src/lib/useAsync';
import { Badge, Button, Card, ErrorView, Loading, Row, Screen, Txt } from '../../src/ui';
import { Feather } from '@expo/vector-icons';
import { radius, useTheme } from '../../src/theme';

const LOOK: Record<string, { label: string; icon: any }> = {
  toy_cowboy: { label: 'Toy cowboy', icon: 'star' },
  pixel_block: { label: 'Block world', icon: 'grid' },
  none: { label: 'Voice only', icon: 'mic' },
};

/** Choose who you talk to. The Talk tab opens with the character you pick here. */
export default function Characters() {
  const { c } = useTheme();
  const router = useRouter();
  const current = useSelectedCharacter();
  const { data, error, loading, reload } = useAsync(() => api.characters(), []);

  const pick = async (id: string) => {
    await selectCharacter(id);
    router.navigate('/');
  };

  return (
    <Screen maxWidth={720}>
      <View style={{ gap: 4 }}>
        <Txt v="label" color={c.primaryText}>Characters</Txt>
        <Txt v="h1">Who do you want to talk to?</Txt>
        <Txt soft>Each character has their own personality, voice and world.</Txt>
      </View>
      {loading && !data ? <Loading /> : error && !data ? <ErrorView error={error} onRetry={reload} /> : (
        <View style={{ gap: 14 }}>
          <Button label="Try expressions" icon="smile" variant="secondary" onPress={() => router.push('/avatar-lab')} />
          {(data ?? []).map((ch: any) => {
            const look = LOOK[ch.avatar_style] ?? LOOK.none;
            const on = ch.id === current;
            return (
              <Card key={ch.id} tone={on ? 'primary' : 'default'} style={{ gap: 12 }}>
                <Row gap={14} align="flex-start">
                  <View style={{ width: 54, height: 54, borderRadius: radius.lg, backgroundColor: c.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
                    <Feather name={look.icon} size={24} color={c.primaryText} />
                  </View>
                  <View style={{ flex: 1, gap: 4 }}>
                    <Txt v="h2">{ch.name}</Txt>
                    <Txt soft style={{ lineHeight: 21 }}>{ch.tagline}</Txt>
                  </View>
                </Row>
                <Row gap={8} wrap>
                  <Badge icon={look.icon} tone="muted" label={look.label} />
                  {(ch.personality_traits ?? []).slice(0, 3).map((t: string) => <Badge key={t} tone="muted" label={t} />)}
                  {ch.locked ? <Badge icon="lock" tone="accent" label="IELTS Pass" /> : null}
                </Row>
                {ch.sample_lines?.[0] ? <Txt v="small" faint style={{ fontStyle: 'italic' }}>"{ch.sample_lines[0]}"</Txt> : null}
                <Button label={on ? 'Talking now' : `Talk to ${ch.name.split(' ').slice(-1)[0]}`} icon={on ? 'check' : 'message-circle'} variant={on ? 'secondary' : 'primary'} onPress={() => pick(ch.id)} />
              </Card>
            );
          })}
        </View>
      )}
    </Screen>
  );
}
