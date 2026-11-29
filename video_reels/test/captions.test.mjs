import test from "node:test";
import assert from "node:assert/strict";
import { findActiveCaption } from "../src/captions.ts";

test("findActiveCaption returns null when chunks list is empty or undefined", () => {
  assert.deepEqual(findActiveCaption(undefined, 500), { chunk: null, wordIndex: -1 });
  assert.deepEqual(findActiveCaption([], 500), { chunk: null, wordIndex: -1 });
});

test("findActiveCaption returns null when currentMs is outside all chunks", () => {
  const sampleChunks = [
    {
      text: "صدام ناري مرتقب",
      startMs: 200,
      endMs: 1200,
      words: [
        { text: "صدام", startMs: 200, endMs: 500 },
        { text: "ناري", startMs: 510, endMs: 800 },
        { text: "مرتقب", startMs: 810, endMs: 1200 },
      ],
    },
  ];

  assert.deepEqual(findActiveCaption(sampleChunks, 50), { chunk: null, wordIndex: -1 });
  assert.deepEqual(findActiveCaption(sampleChunks, 1500), { chunk: null, wordIndex: -1 });
});

test("findActiveCaption identifies correct chunk and active word index", () => {
  const sampleChunks = [
    {
      text: "صدام ناري مرتقب",
      startMs: 200,
      endMs: 1200,
      words: [
        { text: "صدام", startMs: 200, endMs: 500 },
        { text: "ناري", startMs: 510, endMs: 800 },
        { text: "مرتقب", startMs: 810, endMs: 1200 },
      ],
    },
    {
      text: "بين العملاقين اليوم",
      startMs: 1400,
      endMs: 2400,
      words: [
        { text: "بين", startMs: 1400, endMs: 1650 },
        { text: "العملاقين", startMs: 1660, endMs: 2050 },
        { text: "اليوم", startMs: 2060, endMs: 2400 },
      ],
    },
  ];

  // Inside first chunk, word 0
  const r1 = findActiveCaption(sampleChunks, 350);
  assert.equal(r1.chunk?.text, "صدام ناري مرتقب");
  assert.equal(r1.wordIndex, 0);

  // Inside first chunk, word 1
  const r2 = findActiveCaption(sampleChunks, 600);
  assert.equal(r2.chunk?.text, "صدام ناري مرتقب");
  assert.equal(r2.wordIndex, 1);

  // Inside second chunk, word 1 ("العملاقين")
  const r3 = findActiveCaption(sampleChunks, 1800);
  assert.equal(r3.chunk?.text, "بين العملاقين اليوم");
  assert.equal(r3.wordIndex, 1);

  // Micro-gap between word 0 and word 1 in second chunk (1655 ms)
  const r4 = findActiveCaption(sampleChunks, 1655);
  assert.equal(r4.chunk?.text, "بين العملاقين اليوم");
  assert.equal(r4.wordIndex, 0);
});
