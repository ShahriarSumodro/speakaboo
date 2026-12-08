/** Plain text version of lesson markdown, for reading a lesson aloud. */
export const speakable = (md: string) =>
  md.replace(/\*\*|\*|`|#/g, '').replace(/^\s*[-•]\s*/gm, '').replace(/→/g, ' becomes ').replace(/\s+/g, ' ').trim();
