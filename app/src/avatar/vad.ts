/**
 * Voice activity detection for hands-free conversation: watches the microphone level (dB) and says when the learner
 * has started and finished speaking, like the voice mode of ChatGPT or Claude. The noise floor adapts to the room, so a
 * fan or a street does not keep the turn open. No UI or audio code here; it is unit-tested.
 */
export type VadEvent = 'speech_start' | 'speech_end' | 'discard' | null;

export interface VadOptions {
  startFrames: number; // consecutive loud readings before speech counts as started
  endSilenceMs: number; // how long the learner must be quiet before the turn is over
  minSpeechMs: number; // shorter than this is a cough or a bump, not a turn
  maxSpeechMs: number; // safety: cut very long turns
  marginDb: number; // how far above the room noise counts as speech
  minThresholdDb: number;
  ceilingDb: number; // the threshold never goes above this
}

export const VAD_DEFAULTS: VadOptions = { startFrames: 3, endSilenceMs: 1150, minSpeechMs: 400, maxSpeechMs: 30_000, marginDb: 11, minThresholdDb: -50, ceilingDb: -32 };

export class Vad {
  private recent: number[] = []; // the quietest recent readings = the room's noise (never updated while you speak)
  private loud = 0;
  private speaking = false;
  private speechStart = 0;
  private lastLoud = 0;
  private peak = -160;

  constructor(private o: VadOptions = VAD_DEFAULTS) {}

  reset() {
    this.recent = [];
    this.loud = 0;
    this.speaking = false;
    this.peak = -160;
  }

  get isSpeaking() {
    return this.speaking;
  }

  get floor() {
    return this.recent.length ? Math.min(...this.recent) : -60;
  }

  /** Louder than the room by a margin, but never above `ceilingDb`, so starting to talk straight away is still heard. */
  get threshold() {
    return Math.min(Math.max(this.floor + this.o.marginDb, this.o.minThresholdDb), this.o.ceilingDb);
  }

  push(levelDb: number, nowMs: number): VadEvent {
    if (!Number.isFinite(levelDb)) return null;
    if (this.recent.length < 4) { // listen to the room for the first fraction of a second
      this.recent.push(levelDb);
      return null;
    }
    const isLoud = levelDb > this.threshold;
    if (!this.speaking) {
      this.recent.push(levelDb);
      if (this.recent.length > 40) this.recent.shift(); // about 3 seconds of memory
      this.loud = isLoud ? this.loud + 1 : 0;
      if (this.loud >= this.o.startFrames) {
        this.speaking = true;
        this.speechStart = nowMs;
        this.lastLoud = nowMs;
        this.peak = levelDb;
        return 'speech_start';
      }
      return null;
    }
    this.peak = Math.max(this.peak, levelDb);
    // Quiet = well below your own voice, and below the room-noise threshold (a little hysteresis).
    const quietBelow = Math.max(this.threshold - 3, this.peak - 20);
    if (levelDb > quietBelow) this.lastLoud = nowMs;
    const spoke = nowMs - this.speechStart;
    if (nowMs - this.lastLoud >= this.o.endSilenceMs || spoke >= this.o.maxSpeechMs) {
      this.speaking = false;
      this.loud = 0;
      return spoke - (nowMs - this.lastLoud) >= this.o.minSpeechMs ? 'speech_end' : 'discard';
    }
    return null;
  }
}
