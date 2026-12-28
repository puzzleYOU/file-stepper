// The TypeScript twin of `python/src/file_stepper/template.py` and of behave's
// parse matcher. Both are checked against `conformance/cases.json`, so change
// them together.

export type ParamFormat = "raw" | "quoted";

export class TemplateError extends Error {}

const PLACEHOLDER = /\{(\w+)(?:\|(\w+))?\}/g;

export function slug(text: string): string {
  return text
    .normalize("NFKD")
    .replace(/[^\x00-\x7f]/g, "")
    .toLowerCase()
    .replace(/'/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

const FILTERS: Record<string, (value: string) => string> = { slug };

export function render(
  template: string,
  variables: Record<string, string>,
): string {
  const rest = template.replace(PLACEHOLDER, "");
  if (rest.includes("{") || rest.includes("}")) {
    throw new TemplateError(`malformed placeholder in template '${template}'`);
  }
  return template.replace(
    PLACEHOLDER,
    (_, name: string, filter: string | undefined) => {
      if (filter !== undefined && !(filter in FILTERS)) {
        throw new TemplateError(`unknown filter '${filter}' in '${template}'`);
      }
      if (!Object.hasOwn(variables, name)) {
        throw new TemplateError(`unknown variable '${name}' in '${template}'`);
      }
      const value = variables[name];
      return filter === undefined ? value : FILTERS[filter](value);
    },
  );
}

export function unquote(value: string): string {
  if (value.length > 1 && value[0] === value.at(-1) && `'"`.includes(value[0])) {
    return value.slice(1, -1);
  }
  return value;
}

export function convertParam(value: string, format: ParamFormat): string {
  return format === "quoted" ? unquote(value) : value;
}

export interface Field {
  value: string;
  start: number;
  end: number;
}

export type Pattern = (text: string) => Record<string, Field> | undefined;

/**
 * Compile a step pattern with plain `{name}` fields like behave's default
 * parse matcher: each field matches as few characters as possible, at least
 * one, and the pattern must match the whole text.
 */
export function compilePattern(
  pattern: string,
  caseSensitive: boolean,
): Pattern {
  let source = "";
  let last = 0;
  for (const match of pattern.matchAll(/\{(\w+)\}/g)) {
    source += escapeRegExp(pattern.slice(last, match.index)) + `(?<${match[1]}>.+?)`;
    last = match.index + match[0].length;
  }
  source += escapeRegExp(pattern.slice(last));
  const regExp = new RegExp(`^${source}$`, caseSensitive ? "ds" : "dis");

  return (text) => {
    const match = regExp.exec(text);
    if (match === null) {
      return undefined;
    }
    const fields: Record<string, Field> = {};
    for (const [name, [start, end]] of Object.entries(match.indices!.groups ?? {})) {
      fields[name] = { value: text.slice(start, end), start, end };
    }
    return fields;
  };
}

function escapeRegExp(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
