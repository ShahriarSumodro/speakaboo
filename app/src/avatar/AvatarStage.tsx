import React from 'react';
import { Director } from './performance';
import { Stage } from './Stage';
import { Stage2D } from './Stage2D';
import { AnimeStage } from './AnimeStage';
import { VoiceStage } from './VoiceStage';

export type AvatarStyle = 'human_anime' | 'human_3d' | 'pixel_block' | 'none';

/** Picks how a character is drawn: a drawn anime person (or the older 3D one), a 2D block-world creature, or a voice-only portrait. */
export function AvatarStage({ style, director, name }: { style: AvatarStyle; director: Director; name: string }) {
  if (style === 'human_anime') return <AnimeStage director={director} />;
  if (style === 'human_3d') return <Stage director={director} />;
  if (style === 'pixel_block') return <Stage2D director={director} />;
  return <VoiceStage director={director} name={name} />;
}
