import * as assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import * as path from "node:path";
import { test } from "node:test";

import { findLinks } from "../src/links";
import { Manifest } from "../src/manifest";
import { FEATURES, readJson } from "./conformance";

const manifest = Manifest.parse(
  readFileSync(path.join(FEATURES, "file-stepper.json"), "utf8"),
);
const expected = readJson<Record<string, ExpectedLink[]>>("expected-links.json");

interface ExpectedLink {
  line: number;
  start: number;
  end: number;
  path: string;
  exists: boolean;
}

for (const [feature, links] of Object.entries(expected)) {
  test(feature, () => {
    const text = readFileSync(path.join(FEATURES, feature), "utf8");
    const actual = findLinks(text, feature, manifest).map((link) => ({
      line: link.line + 1,
      start: link.start,
      end: link.end,
      path: link.path,
      exists: existsSync(path.join(FEATURES, link.path)),
    }));
    assert.deepEqual(actual, links);
  });
}

test("CRLF line endings", () => {
  const text = readFileSync(path.join(FEATURES, "links.feature"), "utf8");
  const crlf = text.replace(/\n/g, "\r\n");
  assert.deepEqual(
    findLinks(crlf, "links.feature", manifest),
    findLinks(text, "links.feature", manifest),
  );
});
