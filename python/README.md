# file-stepper

behave steps that reference files, with Ctrl+Click links in the editor.

Many behave suites have steps like

```gherkin
Then 'xyz response' response json equals asset 'xyz.json'
```

where the step implementation knows that `'xyz.json'` lives in some
directory derived from the feature file, the scenario name and other step
parameters. With file-stepper, such steps declare that knowledge as a path
template instead of code. The step gets the resolved path, and the
file-stepper VS Code extension resolves the same path to link the parameter
to its file.

## Installation

```sh
pip install file-stepper
```

Requires Python 3.10 or newer and behave 1.2.6 or newer.

## Usage

Derive your steps from `FileStep`. A subclass passing `keyword` and
`patterns` is registered with behave, just like a function decorated with
`@given`, `@when`, `@then` or `@step`:

```python
import json
from pathlib import Path

from file_stepper import FileStep


class AssetStep(FileStep):
    root = Path(__file__).parents[1]  # the features directory
    param_format = "quoted"           # step parameters are written as 'value'


class JsonAsset(AssetStep, keyword="then", patterns=(
    "{key} response json equals asset {file_path}",
)):
    file_param = "file_path"
    template = "assets/{feature_stem}/{scenario|slug}/{file_path}"

    def run(self, context, path, key, file_path):
        expected = json.loads(path.read_text(encoding="utf-8"))
        assert context.responses[key].json() == expected
```

For the step `Then 'page' response json equals asset 'page.json'` in the
scenario `Front page` of `features/cms.feature`, `run` gets
`path=features/assets/cms/front-page/page.json`, `key="page"` and
`file_path="page.json"`.

### Class attributes

| Attribute      | Meaning                                                    |
| -------------- | ---------------------------------------------------------- |
| `root`         | Directory the template is relative to. Also where the manifest goes. |
| `template`     | Path template, see below.                                  |
| `file_param`   | The pattern field the editor links to the file.            |
| `param_format` | `"raw"` (default) passes parameters unchanged; `"quoted"` removes one pair of surrounding `'` or `"`. |

Class attributes may live on intermediate base classes, which are not
registered as long as they pass no `keyword`.

### Patterns

Patterns use behave's default `parse` matcher, limited to plain `{name}`
fields. Every pattern must contain `file_param`, and must provide all
variables the template uses.

Patterns are registered in the given order and behave runs the first step
that matches. A field matches as much text as needed, so list the more
specific patterns first:

```python
patterns=(
    "receiving {event_type} event {path} {state}",
    "receiving {event_type} event {path}",  # would match the above, too
)
```

Invalid definitions raise `FileStepError` when the class is created.

### Templates

`{variable}` inserts a variable, `{variable|slug}` its slug. Paths use `/` as
separator. Variables are the step's parameters and

| Variable       | Value                                                    |
| -------------- | -------------------------------------------------------- |
| `feature_stem` | feature file name without extension                      |
| `feature_dir`  | feature file directory relative to `root`, `.` if same   |
| `scenario`     | scenario name                                            |

`slug` applies NFKD normalization, drops non-ASCII characters, lowercases,
removes apostrophes, replaces other runs of characters outside `a-z0-9` with
`-` and strips leading and trailing `-`: `Updated URL, catalog first`
becomes `updated-url-catalog-first`.

## The manifest

The VS Code extension does not run Python. It reads `file-stepper.json`, a
manifest of all registered steps and their templates:

```sh
python -m file_stepper manifest features/steps          # writes <root>/file-stepper.json
python -m file_stepper manifest features/steps --check  # fails if outdated
```

Regenerate it whenever you add or change steps, and run `--check` in CI.
The manifest lists every step, not only file steps, because the editor has
to know which step behave would pick for a line. All file steps must share
the same `root`.

Steps the extension cannot match, such as regular expression steps or
typed fields like `{count:d}`, are marked as opaque. The editor treats them
as never matching, so they must not reference files.

## Limitations

- No links in `Background` steps or Scenario Outlines in the editor, as
  their file depends on the scenario they run in.
- The editor supports English Gherkin keywords only.
