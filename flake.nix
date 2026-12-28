{
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = import nixpkgs { inherit system; };
        python = pkgs.python313;
      in {
        # Builds the Python package and runs its tests in the sandbox.
        packages.default = python.pkgs.buildPythonPackage {
          pname = "file-stepper";
          version = (pkgs.lib.importTOML ./python/pyproject.toml).project.version;
          pyproject = true;
          src = self;
          sourceRoot = "source/python";
          build-system = [ python.pkgs.hatchling ];
          dependencies = [ python.pkgs.behave ];
          nativeCheckInputs = [ python.pkgs.pytestCheckHook ];
        };

        devShells.default = pkgs.mkShell {
          packages = [
            (python.withPackages (ps: [
              ps.behave
              ps.build
              ps.pytest
            ]))
            pkgs.ruff
            pkgs.nodejs_22
            pkgs.bun
            pkgs.just
          ];
        };
      }
    );
}
