import { describe, expect, it } from 'vitest';
import { chapterOfDay, daysUntil, dayState, notebookCards, partOfDay, pathDays, skillIcon, tapMessage } from '../src/lib/journey';
import type { Journey } from '../src/api/types';

const day = (n: number, extra: object = {}) => ({ day: n, topic_id: `d${n}`, title: `Day ${n}`, title_bn: '', kind: 'lesson' as const, skill: 'listening', minutes: 40, chapter_id: 'c', chapter_title: 'C', done: false, locked: false, upcoming: false, notebook: null, ...extra });
const journey: Journey = {
  course_id: 'x', title: 'x', total_days: 90, free_days: 14, has_pass: false, done_count: 1, next_day: 2, next_topic_id: 'd2',
  parts: [{ number: 1, title: 'Foundations', chapters: [{ id: 'c1', title: 'Know the exam', first_day: 1, last_day: 7 }, { id: 'c2', title: 'Accuracy', first_day: 8, last_day: 14 }] }],
  days: [day(1, { done: true, notebook: { rule: 'A rule', rule_bn: '' } }), day(2)],
};

describe('journey helpers', () => {
  it('maps skills and day kinds to icons', () => {
    expect(skillIcon({ skill: 'listening', kind: 'lesson' })).toBe('headphones');
    expect(skillIcon({ skill: 'speaking', kind: 'lesson' })).toBe('mic');
    expect(skillIcon({ skill: 'anything', kind: 'checkpoint' })).toBe('award');
    expect(skillIcon({ skill: 'reading', kind: 'mixed' })).toBe('shuffle');
  });
  it('finds the part and chapter of a day', () => {
    expect(partOfDay(journey, 9)?.title).toBe('Foundations');
    expect(chapterOfDay(journey, 9)?.id).toBe('c2');
    expect(chapterOfDay(journey, 40)).toBeUndefined();
  });
  it('lists notebook cards only for finished classes', () => {
    expect(notebookCards(journey)).toEqual([{ day: 1, title: 'Day 1', rule: 'A rule', rule_bn: '' }]);
  });
  it('counts days to the exam and ignores bad or past dates', () => {
    const in5 = new Date(Date.now() + 5 * 86400000);
    const iso = `${in5.getFullYear()}-${String(in5.getMonth() + 1).padStart(2, '0')}-${String(in5.getDate()).padStart(2, '0')}`;
    expect(daysUntil(iso)).toBe(5);
    expect(daysUntil('')).toBeNull();
    expect(daysUntil('not a date')).toBeNull();
    expect(daysUntil('2001-01-01')).toBeNull();
  });
});

describe('the path', () => {
  const j: Journey = { ...journey, days: [day(1, { done: true }), day(2), day(3, { upcoming: true }), day(15, { upcoming: false, locked: true })], next_day: 2 };
  it('marks done, current, upcoming and not-yet-written days', () => {
    expect(dayState(j.days[0], j)).toBe('done');
    expect(dayState(j.days[1], j)).toBe('current');
    expect(dayState(j.days[2], j)).toBe('upcoming');
    expect(dayState(undefined, j)).toBe('soon');
    expect(dayState(day(9, { upcoming: false }), j)).toBe('open'); // the server opened it (review mode)
  });
  it('shows a pass lock only when the day is next in order', () => {
    expect(dayState({ ...day(15), locked: true }, { next_day: 15 })).toBe('pass');
    expect(dayState({ ...day(20), locked: true, upcoming: true }, { next_day: 15 })).toBe('upcoming');
  });
  it('lists every day of the book', () => {
    const all = pathDays(j);
    expect(all).toHaveLength(90);
    expect(all[4].state).toBe('soon');
    expect(tapMessage(all[2], j)).toContain('Finish Day 2 first');
  });
});
