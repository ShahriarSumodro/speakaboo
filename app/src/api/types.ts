export interface Profile {
  user_id: string;
  display_name: string;
  age_band: string;
  goal: string;
  level: string;
  daily_goal_minutes: number;
  reminder_time: string;
  theme: string;
  has_parent_pin: boolean;
  language: string;
  exam_type: string;
  target_band: number;
  exam_date: string;
  bangla_help_enabled: boolean;
  onboarding_completed: boolean;
}

export interface Session {
  user_id: string;
  token: string;
  is_new: boolean;
  plan: string;
  display_name: string;
  profile: Profile;
}

export interface Explanation {
  style: 'rule' | 'scenario' | 'contrast';
  title: string;
  blocks: LessonBlock[];
}
export interface LessonBlock {
  id: string;
  kind: string;
  title: string;
  body_md: string;
  body_bn?: string;
}
export interface Variant {
  id: string;
  stem: string;
  passage: string;
  options: string[];
  task_prompt: string;
  audio_script: string;
}
export interface ClassQuestion {
  group_id: string;
  type: 'mcq' | 'tfng' | 'ynng' | 'fill' | 'speak' | 'write';
  skill_tag: string;
  variants_available: number;
  variant: Variant;
}
export interface ProduceTask {
  mode: 'speak' | 'write';
  part: string;
  prompt: string;
  prep_seconds: number;
  target_seconds: number;
  min_words: number;
  checklist: string[];
  model_answer: string;
  ai_mark: boolean;
}
export interface ClassPlan {
  can_do: string[];
  warmup: { prompt: string; options: string[]; reveal: string } | null;
  worked_example: { title: string; task: string; model: string; notes: string[] } | null;
  guided: { prompt: string; hint: string; answer: string }[];
  flashcards: { front: string; back: string; bn: string }[];
  produce: ProduceTask | null;
  notebook: { rule: string; rule_bn: string };
  hook: string;
}
export interface TopicContent {
  topic: { id: string; title: string; title_bn: string; skill: string; estimated_minutes: number };
  style: string;
  blocks: LessonBlock[];
  explanations: Explanation[];
  questions: ClassQuestion[];
  day: number | null;
  kind: string | null;
  class_plan: ClassPlan | null;
}
export interface AnswerResult {
  correct: boolean;
  correct_answer: string;
  explanation: string;
  attempt_no: number;
  recorded: boolean;
  xp_earned?: number;
  day_completed?: boolean;
  words_added?: number;
}

/** A question from the daily review: a question from a class the learner has finished. */
export interface ReviewItem extends ClassQuestion {
  topic_id: string;
  day: number;
  title: string;
}

export interface DailyReview {
  items: ReviewItem[];
  available: number;
  answered_today?: number;
}

export type LearnerGoal = 'everyday' | 'school' | 'job' | 'company' | 'ielts';

export interface JourneyDay {
  day: number;
  topic_id: string;
  title: string;
  title_bn: string;
  kind: 'lesson' | 'mixed' | 'checkpoint';
  skill: string;
  minutes: number;
  chapter_id: string;
  chapter_title: string;
  done: boolean;
  locked: boolean;
  upcoming: boolean;
  notebook: { rule: string; rule_bn: string } | null;
}
export interface Journey {
  course_id: string;
  title: string;
  total_days: number;
  free_days: number;
  has_pass: boolean;
  parts: { number: number; title: string; chapters: { id: string; title: string; first_day: number; last_day: number }[] }[];
  days: JourneyDay[];
  done_count: number;
  next_day: number | null;
  next_topic_id: string | null;
}

export interface SpeakingReport {
  sufficient_evidence: boolean;
  band_low: number | null;
  band_high: number | null;
  range_label: string;
  reason: string;
  wpm: number;
  word_count: number;
  criteria: Record<string, { scored: boolean; band: number | null; range_label: string; evidence: string[]; note: string }>;
  fixes: { quote: string; issue: string; improved: string }[];
  band8_sample: string;
}
export interface WritingReport {
  sufficient_evidence: boolean;
  word_count: number;
  min_words: number;
  band_low: number | null;
  band_high: number | null;
  range_label: string;
  reason: string;
  criteria: Record<string, any>;
  line_fixes: any[];
  band8_sample: string;
}
export interface Plan {
  id: string;
  name: string;
  duration_days: number;
  price_bdt: number;
  description: string;
}

export interface Health {
  status: string;
  environment: string;
  providers: Record<string, { provider: string; model?: string; connected?: boolean }>;
}

/** Feedback on a class's short writing task. Never a band: a few sentences cannot be banded. */
export interface WritingCheck {
  checklist: { item: string; met: boolean; note: string }[];
  strengths: string[];
  fixes: { original: string; better: string; why: string }[];
  remaining_today: number;
}
