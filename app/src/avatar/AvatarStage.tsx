import React from 'react';
import { Director } from './performance';
import { Stage2D } from './Stage2D';
import { VoiceStage } from './VoiceStage';

export type AvatarStyle = 'toy_cowboy' | 'pixel_block' | 'none';

/** Picks how a character is drawn: a blocky toy cowboy, a blocky electric creature, or a voice-only portrait. */
export function AvatarStage({ style, director, name }: { style: AvatarStyle; director: Director; name: string }) {
  if (style === 'toy_cowboy') return <Stage2D key="cowboy" world="cowboy" director={director} />;
  if (style === 'pixel_block') return <Stage2D key="zappo" world="zappo" director={director} />;
  return <VoiceStage director={director} name={name} />;
}
