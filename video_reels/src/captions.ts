export interface CaptionWord {
  text: string;
  startMs: number;
  endMs: number;
}

export interface CaptionChunk {
  text: string;
  startMs: number;
  endMs: number;
  words: CaptionWord[];
}

export interface ActiveCaptionResult {
  chunk: CaptionChunk | null;
  wordIndex: number;
}

/**
 * Given a list of grouped Arabic caption chunks and the current playback time (in ms),
 * returns the active chunk and the 0-based word index of the currently spoken word.
 */
export function findActiveCaption(
  chunks?: CaptionChunk[] | null,
  currentMs: number = 0
): ActiveCaptionResult {
  if (!chunks || chunks.length === 0) {
    return { chunk: null, wordIndex: -1 };
  }

  // Find the chunk that spans currentMs
  const chunk = chunks.find((c) => currentMs >= c.startMs && currentMs <= c.endMs);
  if (!chunk) {
    return { chunk: null, wordIndex: -1 };
  }

  // Find exact word match
  const exactIndex = chunk.words.findIndex(
    (w) => currentMs >= w.startMs && currentMs <= w.endMs
  );
  if (exactIndex !== -1) {
    return { chunk, wordIndex: exactIndex };
  }

  // Micro-gap tolerance: pick the latest word that has already started
  for (let i = chunk.words.length - 1; i >= 0; i--) {
    if (currentMs >= chunk.words[i].startMs) {
      return { chunk, wordIndex: i };
    }
  }

  return { chunk, wordIndex: 0 };
}
