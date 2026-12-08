import React from 'react';
import { View } from 'react-native';
import { useRouter } from 'expo-router';
import { ListRow, Screen, SectionTitle, Stack, Txt } from '../../src/ui';
import { useLayout, useTheme } from '../../src/theme';

const skills = [
  { icon: 'mic', title: 'Speaking', sub: 'Parts 1 to 3 with a band estimate', href: '/practice/speaking' },
  { icon: 'edit-3', title: 'Writing', sub: 'Task 1 and Task 2, marked line by line', href: '/practice/writing' },
  { icon: 'headphones', title: 'Listening', sub: '4 parts, 40 questions', href: '/practice/listening' },
  { icon: 'book-open', title: 'Reading', sub: 'Passages and question types', href: '/practice/reading' },
] as const;
const more = [
  { icon: 'clock', title: 'Full mocks', sub: 'Timed tests and your progress', href: '/practice/mocks' },
  { icon: 'type', title: 'Vocabulary and grammar', sub: 'Word loops, grammar path, pronunciation', href: '/practice/drills' },
  { icon: 'layers', title: 'Words to review', sub: 'Spaced review of your saved words', href: '/practice/words' },
  { icon: 'headphones', title: 'Shadowing', sub: 'Repeat after the model for rhythm', href: '/practice/shadowing' },
  { icon: 'message-circle', title: 'Free talk', sub: 'A relaxed chat to build fluency', href: '/practice/talk' },
] as const;

export default function Practice() {
  const { c } = useTheme();
  const { isWide } = useLayout();
  const router = useRouter();
  const grid = (items: readonly any[]) => (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 12 }}>
      {items.map((s) => (
        <View key={s.title} style={{ flexGrow: 1, flexBasis: isWide ? '47%' : '100%' }}>
          <ListRow icon={s.icon} title={s.title} subtitle={s.sub} onPress={() => router.push(s.href)} />
        </View>
      ))}
    </View>
  );
  return (
    <Screen>
      <View style={{ gap: 4 }}>
        <Txt v="label" color={c.primaryText}>Train a skill</Txt>
        <Txt v="h1">Practice</Txt>
      </View>
      <Stack gap={12}>
        <SectionTitle title="The four skills" />
        {grid(skills)}
      </Stack>
      <Stack gap={12}>
        <SectionTitle title="More" />
        {grid(more)}
      </Stack>
    </Screen>
  );
}
