import React from 'react';
import { api, JOURNEY_COURSE_ID } from '../src/api';
import { useAsync } from '../src/lib/useAsync';
import { notebookCards } from '../src/lib/journey';
import { Badge, Card, Empty, ErrorView, Loading, Screen, Stack, Txt } from '../src/ui';

export default function Notebook() {
  const { data: j, error, loading, reload } = useAsync(() => api.journey(JOURNEY_COURSE_ID), []);
  const cards = j ? notebookCards(j) : [];
  return (
    <Screen maxWidth={720}>
      <Stack gap={4}>
        <Txt v="h1">My notebook</Txt>
        <Txt soft>{j ? `${cards.length} of ${j.total_days} cards. One card for every class you finish.` : ' '}</Txt>
      </Stack>
      {loading && !j ? <Loading /> : error ? <ErrorView error={error} onRetry={reload} /> : cards.length === 0 ? (
        <Empty icon="bookmark" title="Your first card is waiting" message="Finish a class to add it. By Day 90 this is your own summary of the whole book." />
      ) : (
        cards.map((card) => (
          <Card key={card.day} style={{ gap: 8 }}>
            <Badge label={`Day ${card.day}`} tone="accent" />
            <Txt v="title" style={{ lineHeight: 24 }}>{card.rule}</Txt>
            {card.rule_bn ? <Txt soft>{card.rule_bn}</Txt> : null}
          </Card>
        ))
      )}
    </Screen>
  );
}
