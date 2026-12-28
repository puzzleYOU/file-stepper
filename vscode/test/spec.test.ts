import * as assert from "node:assert/strict";
import { describe, test } from "node:test";

import { compilePattern, render, slug, TemplateError, unquote } from "../src/spec";
import { readJson } from "./conformance";

const cases = readJson("cases.json");

describe("slug", () => {
  for (const { input, expected } of cases.slug) {
    test(JSON.stringify(input), () => assert.equal(slug(input), expected));
  }
});

describe("unquote", () => {
  for (const { input, expected } of cases.unquote) {
    test(JSON.stringify(input), () => assert.equal(unquote(input), expected));
  }
});

describe("render", () => {
  for (const { template, variables, expected, error } of cases.render) {
    test(template, () => {
      if (error) {
        assert.throws(() => render(template, variables), TemplateError);
      } else {
        assert.equal(render(template, variables), expected);
      }
    });
  }
});

describe("compilePattern", () => {
  for (const { pattern, caseSensitive, text, expected } of cases.match) {
    test(`${pattern} <- ${text}`, () => {
      const fields = compilePattern(pattern, caseSensitive)(text);
      assert.deepEqual(fields === undefined ? null : { ...fields }, expected);
    });
  }
});
