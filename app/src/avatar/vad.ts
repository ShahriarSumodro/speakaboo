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
}

export const VAD_DEFAULTS: VadOptions = { startFrames: 3, endSilenceMs: 1150, minSpeechMs: 400, maxSpeechMs: 45_000, marginDb: 11, minThresholdDb: -50 };

export class Vad {
  private floor = -60;
  private seeded = 0;
  private loud = 0;
  private speaking = false;
  private speechStart = 0;
  private lastLoud = 0;

  constructor(private o: VadOptions = VAD_DEFAULTS) {}

  reset() {
    this.seeded = 0;
    this.loud = 0;
    this.speaking = false;
  }

  get isSpeaking() {
    return this.speaking;
  }

  get threshold() {
    return Math.max(this.floor + this.o.marginDb, this.o.minThresholdDb);
  }

  push(levelDb: number, nowMs: number): VadEvent {
    if (!Number.isFinite(levelDb)) return null;
    if (this.seeded < 4) { // learn the room's noise during the first fraction of a second
      this.floor = this.seeded === 0 ? levelDb : Math.min(this.floor, levelDb) * 0.5 + this.floor * 0.5;
      this.seeded += 1;
      return null;
    }
    const isLoud = levelDb > this.threshold;
    if (!this.speaking) {
      if (!isLoud && levelDb < this.floor + 6) this.floor += (levelDb - this.floor) * 0.05; // drift with the room
      this.loud = isLoud ? this.loud + 1 : 0;
      if (this.loud >= this.o.startFrames) {
        this.speaking = true;
        this.speechStart = nowMs;
        this.lastLoud = nowMs;
        return 'speech_start';
      }
      return null;
    }
    if (levelDb > this.threshold - 3) this.lastLoud = nowMs; // a little hysteresis so a soft word does not end the turn
    const spoke = nowMs - this.speechStart;
    if (nowMs - this.lastLoud >= this.o.endSilenceMs || spoke >= this.o.maxSpeechMs) {
      this.speaking = false;
      this.loud = 0;
      return spoke - (nowMs - this.lastLoud) >= this.o.minSpeechMs ? 'speech_end' : 'discard';
    }
    return null;
  }
}
