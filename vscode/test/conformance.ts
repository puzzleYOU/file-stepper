import { readFileSync } from "node:fs";
import * as path from "node:path";

export const CONFORMANCE = path.resolve(__dirname, "../../../conformance");
export const FEATURES = path.join(CONFORMANCE, "features");

export function readJson<T = any>(...segments: string[]): T {
  return JSON.parse(readFileSync(path.join(CONFORMANCE, ...segments), "utf8"));
}
