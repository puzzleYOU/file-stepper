# file-stepper

Ctrl+Click from a behave step to the file it references.

Many behave suites have steps like

```gherkin
Then 'xyz response' response json equals asset 'xyz.json'
```

where the step implementation knows that `'xyz.json'` lives in some
directory derived from the feature file, the scenario name and other step
parameters. With the `file-stepper` Python package, such steps declare that
knowledge as a path template. This extension reads the templates and turns
the file parameters in `.feature` files into links.

## Features

- **Links:** Ctrl+Click (Cmd+Click on macOS) on a file parameter opens the
  file. Hovering shows its path.
- **Missing files:** parameters pointing to files that do not exist get a
  warning in the editor and in the Problems panel.
- **No Python needed:** the extension only reads `file-stepper.json`, so it
  works without a configured Python environment.

## Installation

Download the `.vsix` from the
[latest release](https://github.com/puzzleYOU/file-stepper/releases/latest)
and install it:

```sh
code --install-extension file-stepper-<version>.vsix
```

## Requirements

The steps must be written with the `file-stepper` Python package:

```python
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

    def run(self, context, path, key, file_path): ...
```

The package writes the manifest the extension reads:

```sh
python -m file_stepper manifest features/steps          # writes features/file-stepper.json
python -m file_stepper manifest features/steps --check  # fails if outdated, for CI
```

Regenerate the manifest whenever you add or change file steps. The extension
reloads it automatically.

## How it works

The extension activates in workspaces containing a `file-stepper.json`. For
each `.feature` file, it uses the nearest manifest in the file's directory or
one of its parents.

The manifest lists every step in behave's matching order, together with the
path templates of the file steps. The extension matches each step line like
behave does, using the first step whose pattern fits, and renders the
template with the step's parameters and these variables:

| Variable       | Value                                                    |
| -------------- | -------------------------------------------------------- |
| `feature_stem` | feature file name without extension                      |
| `feature_dir`  | feature file directory relative to the root, `.` if same |
| `scenario`     | scenario name                                            |

`{scenario|slug}` turns a name like `Updated URL, catalog first` into
`updated-url-catalog-first`.

## Limitations

- English Gherkin keywords only.
- No links in `Background` steps or Scenario Outlines, as their file depends
  on the scenario they run in.
- Step patterns can only use plain `{name}` fields. Steps using typed fields
  like `{count:d}` or regular expressions are ignored by the extension and
  must not reference files.
