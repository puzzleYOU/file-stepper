# file-stepper

Ctrl+Click from a behave step to the file it references.

Many behave suites have steps like

```gherkin
Then 'xyz response' response json equals asset 'xyz.json'
```

where the step implementation knows that `'xyz.json'` lives in some
directory derived from the feature file, the scenario name and other step
parameters. file-stepper moves that knowledge into a declarative path
template, so that both the step implementation and the editor resolve the
same file.

- `python/`: the `file_stepper` package. `FileStep` base class for behave
  steps and the `python -m file_stepper manifest` command. See
  [python/README.md](python/README.md).
- `vscode/`: the VS Code extension. Document links and missing file warnings
  in `.feature` files.
- `conformance/`: cases both implementations are tested against.

## Usage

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
        expected = json.loads(path.read_text())
        ...
```

Then write the manifest for the editor, and check it in CI:

```sh
python -m file_stepper manifest features/steps          # writes features/file-stepper.json
python -m file_stepper manifest features/steps --check  # fails if outdated
```

### Installation

- Python package: `pip install file-stepper`
- VS Code extension: download the `.vsix` from the
  [latest release](https://github.com/puzzleYOU/file-stepper/releases/latest)
  and run `code --install-extension file-stepper-<version>.vsix`.

The extension activates in workspaces containing a `file-stepper.json`. For
each `.feature` file, it uses the nearest manifest in the file's directory or
above. File parameters become links, and parameters pointing to missing files
get a warning. It never runs Python, so regenerate the manifest after
changing steps.
See [vscode/README.md](vscode/README.md) for details.

## Development

The nix flake provides Python, Node.js, bun, ruff and just; with direnv,
`.envrc` loads it automatically.

```sh
just test              # lint, Python tests, extension tests
just wheel             # python/dist/
just vsix              # vscode/file-stepper-<version>.vsix
just fixture-manifest  # after changing conformance/features/steps/
nix build              # Python tests in the nix sandbox
```

Changes to the matching or path rules must be made in both implementations,
`python/src/file_stepper/template.py` and `vscode/src/spec.ts`, and covered
by `conformance/cases.json`.

## Releasing

1. Set the same version in `python/pyproject.toml` and
   `vscode/package.json`.
2. Create a GitHub release with the tag `v<version>`.

Publishing the release builds the Python package and uploads it to PyPI, and
attaches the `.vsix` to the release. Both workflows fail if the tag does not
match the versions. PyPI uploads use
[trusted publishing](https://docs.pypi.org/trusted-publishers/) for the
`python-publish.yml` workflow.

## Specification

Both implementations follow these rules; `conformance/` pins them.

**Manifest.** `file-stepper.json` lies in the `root` of the file steps. It
lists every registered step per keyword (`given`, `when`, `then`, `step`) in
registration order, because behave uses the first matching step:

```json
{
  "version": 1,
  "caseSensitive": true,
  "steps": {
    "then": [
      { "pattern": "{key} response json is {doc}" },
      {
        "pattern": "{key} response json equals asset {file_path}",
        "file": {
          "param": "file_path",
          "template": "assets/{feature_stem}/{scenario|slug}/{file_path}",
          "paramFormat": "quoted"
        }
      }
    ]
  }
}
```

Steps the extension cannot match, such as regular expression steps or typed
fields like `{count:d}`, are marked `"opaque": true` and never match in the
editor. File steps must not be opaque.

**Patterns.** Only plain `{name}` fields. A field matches one or more
characters, as few as possible; the pattern must match the whole step text.
Matching is case-sensitive unless `caseSensitive` is false (behave < 1.2.7).

**Templates.** `{variable}` or `{variable|slug}`, relative to the manifest's
directory, with `/` as separator. Variables are the step parameters and

| Variable       | Value                                                    |
| -------------- | -------------------------------------------------------- |
| `feature_stem` | feature file name without extension                      |
| `feature_dir`  | feature file directory relative to the root, `.` if same |
| `scenario`     | scenario name                                            |

**slug.** NFKD normalization, non-ASCII characters dropped, lowercase,
apostrophes removed, other runs of characters outside `a-z0-9` replaced by
`-`, leading and trailing `-` removed. For ASCII text, this equals
`python-slugify`.

**Parameter formats.** `raw` passes parameters unchanged. `quoted` removes
one pair of matching surrounding `'` or `"`.

## Limits

- English Gherkin keywords only.
- No links in `Background` steps or Scenario Outlines.
