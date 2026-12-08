import { describe, expect, it } from 'vitest';
import { speakable } from '../src/lib/text';

describe('speakable', () => {
  it('strips markdown so a lesson can be read aloud', () => {
    expect(speakable('**Bold** and *italic*\n- one\n- two')).toBe('Bold and italic one two');
    expect(speakable('past → became')).toBe('past becomes became');
  });
});
