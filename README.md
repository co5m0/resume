# resume

co5mo's resume repository.

## [Resume File [PDF]](./resume.pdf)

## Usage

The `resume.json` is compatible with [Resumake](https://resumake.io/). To
generate the public PDF, run this command from the repository root:

```sh
nix run
```

This command builds the PDF and replaces `./resume.pdf` with a writable copy.
To build without replacing `./resume.pdf`, run `nix build`.
The build output is available at `result/resume.pdf`.

The build uses XeLaTeX with selected TeX Live packages and fonts instead of
Tectonic's full bundle. The development shell uses the same compiler.

To run the public and private generation checks, use `nix flake check`.

Keep `git-crypt` locked when you run Nix commands. Nix copies tracked flake
files into its store, where other local users can read them.

To use the script, enter the development shell:

```sh
nix develop
./generate.sh
```

For a private PDF, unlock `git-crypt` inside the shell before you run
`./generate.sh`.

The script always generates the public `resume.pdf`. If `resume.secret.json`
contains valid JSON, the script also generates `resume.secret.pdf` with private data.
`git-crypt` encrypts `resume.secret.json`.

## Résumé format versions

The public JSON uses [schema 1.0.0](schemas/resume-1.0.0.schema.json) (JSON Schema Draft 2020-12).
Git tracks edits to the résumé. Change the schema version only when the data format changes.

- `$schema` points editors to the local schema file. `schemaVersion` selects the validator.
- Keep released schema files intact. Copy the previous file and update its filename, ID, title and both version constants. Use a major version for breaking changes, a minor version for compatible additions and a patch for clarifications.
- Migrate the public JSON by updating both fields and any affected data. Update the template and extraction checks if the displayed fields change. Earlier schema versions validate historical data but do not guarantee compatibility with the current template.

Run `nix build` to validate before rendering. To validate independently with Python and jsonschema 4.23, run `python schemas/validate.py` from the repository root. Validation applies to the complete public document. The encrypted private override remains a partial document.
