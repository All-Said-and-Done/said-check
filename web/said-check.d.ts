// Types for said-check (npm). The checker itself is web/said-check.js.

export type Severity = "error" | "warning" | "info";

export interface Word {
  text: string;
  /** ASR confidence 0..1, if known */
  confidence?: number | null;
}

export interface Cue {
  /** 1-based position in the file */
  index: number;
  /** seconds */
  start: number;
  /** seconds */
  end: number;
  /** caption lines with markup removed */
  lines: string[];
  words: Word[];
}

export interface Issue {
  rule: string;
  severity: Severity;
  /** the cue's index */
  cue: number;
  message: string;
}

export interface Profile {
  max_chars_per_line: number;
  max_lines: number;
  max_chars_per_second: number;
  /** seconds */
  min_duration: number;
  /** seconds */
  max_duration: number;
  /** seconds between cues */
  min_gap: number;
  /** flag words below this ASR confidence */
  low_confidence: number;
}

export const DEFAULT_PROFILE: Readonly<Profile>;

/** Parse SRT or WebVTT text. Throws on a malformed timestamp. */
export function parseText(text: string): Cue[];

/** Check cues; any profile fields you leave out use the defaults. */
export function check(cues: Cue[], profile?: Partial<Profile>): Issue[];

export function parseTimestamp(value: string): number;

/** Seconds to "HH:MM:SS.mmm". */
export function formatTimestamp(seconds: number): string;
