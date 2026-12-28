import * as path from "node:path";

import type { Keyword, Manifest } from "./manifest";
import { convertParam, render } from "./spec";

export interface Link {
  /** Zero-based line in the feature file. */
  line: number;
  /** Start and end column of the file parameter, in UTF-16 code units. */
  start: number;
  end: number;
  /** Path relative to the manifest's directory, with `/` as separator. */
  path: string;
}

const STEP = /^(\s*)(Given|When|Then|And|But)(\s+)(.*?)\s*$/;
const HEADER =
  /^\s*(Feature|Rule|Background|Scenario|Example|Scenario Outline|Scenario Template|Examples|Scenarios)\s*:(.*)$/;
const DOC_STRING = /^\s*("""|```)/;

/**
 * Find the file parameters of the steps in a feature file.
 *
 * @param featurePath The feature file relative to the manifest's directory,
 *   with `/` as separator.
 */
export function findLinks(
  text: string,
  featurePath: string,
  manifest: Manifest,
): Link[] {
  const builtins = {
    feature_stem: path.posix.basename(featurePath).replace(/\.[^.]*$/, ""),
    feature_dir: path.posix.dirname(featurePath),
  };
  const links: Link[] = [];
  // Background steps and outlines have no single scenario to resolve with.
  let scenario: string | undefined;
  let keyword: Keyword = "given";
  let docString: string | undefined;

  const lines = text.split(/\r?\n/);
  for (const [index, line] of lines.entries()) {
    const fence = DOC_STRING.exec(line)?.[1];
    if (docString !== undefined) {
      if (fence === docString) {
        docString = undefined;
      }
      continue;
    }
    if (fence !== undefined) {
      docString = fence;
      continue;
    }

    const header = HEADER.exec(line);
    if (header !== null) {
      const [, kind, name] = header;
      scenario = kind === "Scenario" || kind === "Example" ? name.trim() : undefined;
      keyword = "given";
      continue;
    }

    const step = STEP.exec(line);
    if (step === null) {
      continue;
    }
    const [, indent, stepKeyword, gap, stepText] = step;
    if (stepKeyword !== "And" && stepKeyword !== "But") {
      keyword = stepKeyword.toLowerCase() as Keyword;
    }
    if (scenario === undefined) {
      continue;
    }
    const found = manifest.findStep(keyword, stepText);
    const file = found?.step.file;
    if (found === undefined || file === undefined) {
      continue;
    }

    const params: Record<string, string> = {};
    for (const [name, field] of Object.entries(found.fields)) {
      params[name] = convertParam(field.value, file.paramFormat);
    }
    const target = render(file.template, { ...params, ...builtins, scenario });
    const field = found.fields[file.param];
    const offset = indent.length + stepKeyword.length + gap.length;
    links.push({
      line: index,
      start: offset + field.start,
      end: offset + field.end,
      path: path.posix.normalize(target),
    });
  }
  return links;
}
