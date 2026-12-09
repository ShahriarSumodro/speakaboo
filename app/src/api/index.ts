import { Platform } from 'react-native';
import { File } from 'expo-file-system';
import { client } from './client';
import type {
  AnswerResult,
  DailyReview,
  Health,
  Journey,
  Profile,
  Session,
  SpeakingReport,
  WritingCheck,
  TopicContent,
  WritingReport,
} from './types';

export { ApiError, client } from './client';
export * from './types';

/** Work out the audio container so the server's speech-to-text reads it correctly. */
function audioFormatOf(blobType: string, uri: string): string {
  const t = `${blobType} ${uri}`.toLowerCase();
  if (t.includes('webm')) return 'webm';
  if (t.includes('ogg')) return 'ogg';
  if (t.includes('mp4') || t.includes('m4a') || t.includes('aac')) return 'm4a';
  if (t.includes('mp3') || t.includes('mpeg')) return 'mp3';
  return 'wav';
}

/** Build multipart form data from a recording (a blob URL on the web, a file URI on phones). */
export async function audioForm(uri: string, fields: Record<string, string> = {}): Promise<FormData> {
  const form = new FormData();
  for (const [k, v] of Object.entries(fields)) form.append(k, v);
  if (Platform.OS === 'web') {
    const blob = await (await fetch(uri)).blob();
    const format = audioFormatOf(blob.type, '');
    form.append('audio_format', format);
    form.append('audio', blob, `recording.${format}`);
  } else {
    const format = audioFormatOf('', uri);
    form.append('audio_format', format);
    form.append('audio', new File(uri) as any); // an Expo File is a Blob; see expo-file-system
  }
  return form;
}

export interface AvatarWelcome {
  conversation_id: string;
  character: { id: string; name: string; tagline: string };
  resumed: boolean;
  greeting: string;
  performance: import('../avatar/performance').Performance;
  tts_error: string | null;
  server_time_ms: number;
}

const qs = (o: Record<string, string | undefined>) => {
  const parts = Object.entries(o).filter(([, v]) => v).map(([k, v]) => `${k}=${encodeURIComponent(v!)}`);
  return parts.length ? `?${parts.join('&')}` : '';
};

export const api = {
  // ---- accounts
  health: () => client.json<Health>('GET', '/api/health'),
  deviceAuth: (device_id: string) => client.json<Session>('POST', '/api/auth/device', { device_id }),
  register: (b: { email: string; password: string; display_name?: string; device_id?: string }) => client.json<Session>('POST', '/api/auth/register', b),
  login: (email: string, password: string) => client.json<Session>('POST', '/api/auth/login', { email, password }),
  me: () => client.json<{ user_id: string; has_account: boolean; email: string }>('GET', '/api/auth/me'),
  profile: () => client.json<Profile>('GET', '/api/auth/profile'),
  updateProfile: (u: Partial<Profile>) => client.json<Profile>('PUT', '/api/auth/profile', u),

  // ---- journey and classes
  journey: (courseId: string) => client.json<Journey>('GET', `/api/course/${courseId}/journey`),
  classContent: (courseId: string, topicId: string) => client.json<TopicContent>('GET', `/api/course/${courseId}/topics/${topicId}`),
  /** AI feedback on the short writing task of a class (no band; capped per day). */
  checkWriting: (courseId: string, topicId: string, text: string) => client.json<WritingCheck>('POST', '/api/course/check-writing', { course_id: courseId, topic_id: topicId, text }),
  /** A few questions from classes already finished (spaced review). */
  dailyReview: (courseId: string, count = 8) => client.json<DailyReview>('GET', `/api/course/${courseId}/review?count=${count}`),
  answer: (b: { course_id: string; topic_id: string; group_id: string; variant_id: string; answer: string; style: string }) =>
    client.json<AnswerResult>('POST', '/api/course/answer', b),
  explain: (b: { course_id: string; topic_id: string; mode: string; group_id?: string; variant_id?: string; learner_answer?: string }) =>
    client.json<{ explanation: string; remaining_today: number }>('POST', '/api/course/explain', b),

  // ---- speaking
  speakingSets: () => client.json<{ sets: any[]; read_aloud_scripts: any[] }>('GET', '/api/ielts-speaking/sets'),
  speakingHint: (b: { set_id: string; part: string; mode: string; bangla_help_enabled: boolean }) => client.json<any>('POST', '/api/ielts-speaking/hint', b),
  transcribe: async (uri: string) => client.form<{ transcript: string; duration_seconds: number }>('/api/ielts-speaking/transcribe', await audioForm(uri)),
  evaluateSpeaking: (b: { user_id?: string; set_id: string; part: string; mode: string; prompt: string; transcript: string; duration_seconds: number }) =>
    client.json<{ attempt_id: string; report: SpeakingReport; comparison: any }>('POST', '/api/ielts-speaking/evaluate', b),

  // ---- writing
  writingTasks: (examType?: string) => client.json<{ tasks: any[] }>('GET', '/api/ielts-writing/tasks' + qs({ exam_type: examType })),
  evaluateWriting: (b: { user_id?: string; task_id: string; essay_text: string }) =>
    client.json<{ attempt_id: string | null; report: WritingReport; comparison: any }>('POST', '/api/ielts-writing/evaluate', b),

  // ---- listening and reading
  listeningTests: () => client.json<{ tests: any[] }>('GET', '/api/ielts-listening/tests'),
  listeningTest: (id: string, mode = 'learn') => client.json<any>('GET', `/api/ielts-listening/tests/${id}?mode=${mode}`),
  listeningAudio: (b: { user_id?: string; test_id: string; part_number: number; mode: string }) => client.bytes('POST', '/api/ielts-listening/part-audio', b),
  previewAudio: (characterId: string) => client.bytes('GET', `/api/characters/${characterId}/preview-audio`),
  gradeListening: (b: { user_id?: string; test_id: string; mode: string; answers: Record<string, string> }) => client.json<{ report: any }>('POST', '/api/ielts-listening/grade', b),
  readingTests: (examType?: string) => client.json<{ tests: any[] }>('GET', '/api/ielts-reading/tests' + qs({ exam_type: examType })),
  readingTest: (id: string) => client.json<any>('GET', `/api/ielts-reading/tests/${id}`),
  gradeReading: (b: { user_id?: string; test_id: string; mode: string; answers: Record<string, string> }) => client.json<{ report: any }>('POST', '/api/ielts-reading/grade', b),

  // ---- mocks, bank, progress
  mocks: () => client.json<any>('GET', '/api/exams/mocks'),
  examProgress: (userId: string) => client.json<any>('GET', `/api/exams/progress/${userId}`),
  bandTrend: () => client.json<any>('GET', '/api/progress/band-trend'),

  // ---- drills and vocabulary
  bookCatalog: (bangla: boolean) => client.json<any>('GET', `/api/book/catalog?bangla_help_enabled=${bangla}`),
  grammarPath: (userId: string, bangla: boolean) => client.json<any>('GET', `/api/book/grammar/${userId}?bangla_help_enabled=${bangla}`),
  vocabReuse: (b: { user_id?: string; loop_id: string; response_text: string }) => client.json<any>('POST', '/api/book/vocab-loop/reuse', b),
  vocabulary: (userId: string) => client.json<any[]>('GET', `/api/learning/vocabulary/${userId}`),
  dueVocabulary: (userId: string) => client.json<any[]>('GET', `/api/learning/vocabulary/${userId}/due`),
  addWord: (userId: string, b: { word_or_phrase: string; context_sentence?: string }) => client.json<any>('POST', `/api/learning/vocabulary/${userId}`, b),
  reviewWord: (userId: string, itemId: string, remembered: boolean) => client.json<any>('POST', `/api/learning/vocabulary/${userId}/review/${itemId}`, { remembered }),
  shadowing: () => client.json<any[]>('GET', '/api/learning/shadowing'),
  evaluateShadowing: (b: { user_id?: string; script_id: string; transcript: string; duration_seconds: number }) => client.json<any>('POST', '/api/learning/shadowing/evaluate', b),
  progress: (userId: string) => client.json<any>('GET', `/api/learning/progress/${userId}`),
  referral: (userId: string) => client.json<any>('GET', `/api/learning/referral/${userId}`),

  // ---- talk
  characters: () => client.json<any[]>('GET', '/api/characters/'),
  startConversation: (b: { user_id: string; character_id: string }) => client.json<any>('POST', '/api/conversation/start', b),
  hint: (conversation_id: string) => client.json<any>('POST', '/api/conversation/hint', { conversation_id }),
  summary: (conversation_id: string) => client.json<any>('POST', '/api/conversation/summary', { conversation_id }),
  avatarWelcome: (b: { character_id?: string; conversation_id?: string; wake?: boolean; in_place?: boolean; practice?: { title: string; can_do: string[]; words: string[] } }) => client.json<AvatarWelcome>('POST', '/api/avatar/welcome', b),
  // character_id lets the server pick the conversation up again if it restarted mid-chat
  avatarTurn: async (conversationId: string, uri: string, characterId: string) =>
    client.form<{ accepted: boolean }>('/api/avatar/turn', await audioForm(uri, { conversation_id: conversationId, character_id: characterId })),
  avatarWake: async (uri: string) => client.form<{ character_id: string | null; transcript: string }>('/api/avatar/wake', await audioForm(uri)),
  avatarTime: () => client.json<{ server_time_ms: number }>('GET', '/api/avatar/time'),
  turn: async (conversationId: string, uri: string) =>
    client.form<any>('/api/conversation/turn', await audioForm(uri, { conversation_id: conversationId })),

  // ---- money, usage, privacy
  plans: () => client.json<any>('GET', '/api/payment/plans'),
  checkout: (b: { user_id: string; gateway: string; purpose: string }) => client.json<any>('POST', '/api/payment/checkout', b),
  verify: (b: { payment_id: string; gateway: string; verification_token: string }) => client.json<any>('POST', '/api/payment/verify', b),
  manualTrx: (b: { trx_id: string; gateway: string; purpose: string }) => client.json<any>('POST', '/api/payment/manual-trxid', b),
  usage: (userId: string) => client.json<any>('GET', `/api/usage/${userId}/daily`),
  deleteMyData: (userId: string) => client.json<any>('DELETE', `/api/privacy/user/${userId}`),
  events: (events: any[]) => client.json<any>('POST', '/api/reliability/events', { events }),
};

export const JOURNEY_COURSE_ID = 'ielts_journey_v1';
