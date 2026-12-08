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
