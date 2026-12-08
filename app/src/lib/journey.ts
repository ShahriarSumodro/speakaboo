import type { IconName } from '../ui';
import type { Journey, JourneyDay } from '../api';

export function skillIcon(day: Pick<JourneyDay, 'skill' | 'kind'>): IconName {
  if (day.kind === 'checkpoint') return 'award';
  if (day.kind === 'mixed') return 'shuffle';
  switch (day.skill) {
    case 'listening': return 'headphones';
    case 'reading': return 'book-open';
    case 'writing': return 'edit-3';
    case 'speaking': return 'mic';
    case 'grammar': return 'type';
    case 'vocabulary': return 'layers';
    default: return 'compass';
  }
}

export const nextClass = (j: Journey): JourneyDay | undefined => j.days.find((d) => d.day === j.next_day && d.topic_id === j.next_topic_id);
export const dayOf = (j: Journey, n: number) => j.days.find((d) => d.day === n);
export const partOfDay = (j: Journey, n: number) => j.parts.find((p) => p.chapters.some((c) => n >= c.first_day && n <= c.last_day));
export const chapterOfDay = (j: Journey, n: number) => j.parts.flatMap((p) => p.chapters).find((c) => n >= c.first_day && n <= c.last_day);
export const notebookCards = (j: Journey) => j.days.filter((d) => d.notebook).map((d) => ({ day: d.day, title: d.title, ...d.notebook! }));

/** Whole days from today to the exam (null if not set or already past). */
export function daysUntil(examDate: string): number | null {
  const t = Date.parse(examDate);
  if (!examDate || Number.isNaN(t)) return null;
  const now = new Date();
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  const days = Math.round((t - today) / 86400000);
  return days < 0 ? null : days;
}

/** How a day looks on the path. Classes are taken in order, so most future days are "upcoming" (not openable yet). */
export type DayState = 'done' | 'current' | 'upcoming' | 'open' | 'pass' | 'soon';
export interface PathDay {
  day: number;
  state: DayState;
  title: string;
  minutes: number;
  topicId: string | null;
  kind: JourneyDay['kind'] | null;
  skill: string;
}

export function dayState(d: JourneyDay | undefined, j: Pick<Journey, 'next_day'>): DayState {
  if (!d) return 'soon'; // not written yet
  if (d.done) return 'done';
  if (d.upcoming) return 'upcoming';
  if (d.locked) return 'pass';
  return d.day === j.next_day ? 'current' : 'open'; // 'open' = server allows it (review mode)
}

/** All days of the book, written or not, in order, with the state each one shows. */
export function pathDays(j: Journey): PathDay[] {
  return Array.from({ length: j.total_days }, (_, i) => {
    const n = i + 1;
    const d = dayOf(j, n);
    return { day: n, state: dayState(d, j), title: d?.title ?? '', minutes: d?.minutes ?? 0, topicId: d?.topic_id ?? null, kind: d?.kind ?? null, skill: d?.skill ?? '' };
  });
}

export function tapMessage(p: PathDay, j: Pick<Journey, 'next_day'>): string {
  if (p.state === 'soon') return `Day ${p.day} is still being written.`;
  if (p.state === 'upcoming') return j.next_day && j.next_day < p.day ? `Finish Day ${j.next_day} first. Classes open in order.` : 'Finish the earlier class first.';
  return '';
}
