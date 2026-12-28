import { compilePattern, type ParamFormat, type Pattern } from "./spec";

export const MANIFEST_NAME = "file-stepper.json";

const KEYWORDS = ["given", "when", "then", "step"] as const;
export type Keyword = (typeof KEYWORDS)[number];

export interface FileSpec {
  param: string;
  template: string;
  paramFormat: ParamFormat;
}

interface StepEntry {
  pattern: string;
  opaque?: boolean;
  file?: FileSpec;
}

interface ManifestJson {
  version: number;
  caseSensitive: boolean;
  steps: Partial<Record<Keyword, StepEntry[]>>;
}

export interface Step {
  match: Pattern;
  file?: FileSpec;
}

export class ManifestError extends Error {}

export class Manifest {
  private constructor(private readonly steps: Record<Keyword, Step[]>) {}

  static parse(text: string): Manifest {
    const json = JSON.parse(text) as ManifestJson;
    if (json.version !== 1) {
      throw new ManifestError(`unsupported manifest version ${json.version}`);
    }
    const steps = {} as Record<Keyword, Step[]>;
    for (const keyword of KEYWORDS) {
      steps[keyword] = (json.steps[keyword] ?? [])
        .filter((entry) => !entry.opaque)
        .map((entry) => ({
          match: compilePattern(entry.pattern, json.caseSensitive),
          file: entry.file,
        }));
    }
    return new Manifest(steps);
  }

  /** The step behave would run, if the editor can tell. */
  findStep(keyword: Keyword, text: string) {
    const candidates =
      keyword === "step"
        ? this.steps.step
        : [...this.steps[keyword], ...this.steps.step];
    for (const step of candidates) {
      const fields = step.match(text);
      if (fields !== undefined) {
        return { step, fields };
      }
    }
    return undefined;
  }
}
