# Registry and mappings for external metadata

This repository prototypes schemas for [PEP-725](https://peps.python.org/pep-0725/)-adjacent PURL-like registry and downstream mappings could look like.

A Streamlit app to navigate the examples is published at https://external-metadata-mappings.streamlit.app.

## Overview of contents

There are three schemas, all built from `schemas/schemas.py` and stored as JSON schemas in `schemas/v2/`:

- `central-registry.schema.json`: Defines the list of canonical identifiers, and its most common "providers". A concrete example of how this schema applies to a real life scenario is given in `data/v2/registry.json`.
- `known-ecosystems.schema.json`: Defines the list of ecosystems that are known to provide a mapping (located at the given URL), as well as their package manager names. An example is given in `data/v2/known-ecosystems.json`.
- `external-mapping.schema.json`: Defines how the mappings that provide package names for canonical identifiers would look like. These are designed to be hosted by the target ecosystems (e.g. Linux distributions, Homebrew, Winget, conda-forge, etc). Concrete examples can be found under the `data/v2/*.mapping.json` files.

### Versioning

Clients (e.g. [`pyproject-external`](https://github.com/jaimergp/pyproject-external)) fetch these files from
this repository's default branch, so their paths are part of the public interface. Schemas and data are
versioned together in `schemas/vN/` and `data/vN/`, and each file declares its `schema_version: N`.

- Backwards compatible changes (new identifiers, new mappings, fixes) are made in place in the latest version.
- Backwards incompatible changes (e.g. changing the identifier scheme) go into a new `vN+1/` directory:
  bump `SCHEMA_VERSION` in `schemas/schemas.py` and `app.py`, regenerate the schemas, copy the data over, and add the corresponding `check-jsonschema` hooks in `.pre-commit-config.yaml`. The previous `vN/` files stay in place so released clients keep working. They are no longer updated, and can be removed once no supported client uses them.

Version history:

- `v2`: identifiers are `pkg:` PURLs (e.g. `pkg:generic/zlib`).
- ~~`v1`~~: skipped to avoid confusion with some v0 files having `schema_version: 1`.
- `v0`: identifiers used the `dep:` scheme (e.g. `dep:generic/zlib`). Used by `pyproject-external<0.2`. Removed from `main`, find them under the `v0` tag.

The Streamlit app can be found in the `app.py` file.

The `scripts/` folder hosts custom linting logic used in the `pre-commit` configuration file.

## Design decisions

- A single registry implementation is assumed to exist.
- Many mappings can exist, each maintained by different communities if necessary. They are meant to refer to the single registry as the source of canonical identifiers that can be mapped to ecosystem-native package specifiers.
- A canonical identifier is defined in a registry by an `definitions` entry that does not provide any other `pkg:` identifier. If it only provides one or more `pkg:virtual/` identifiers, it is still considered canonical.
- Mappings are only required to provide mapped values for canonical identifiers. They can still provide for non-canonical ones, but it's not necessary. If the ecosystem has not packaged the project behind a canonical identifier, then `specs` must be an empty list.

## Open questions

- Should an ecosystem map `pkg:virtual/` packages, their immediate concrete `pkg:` providers, or both?

## Contributing

- Run `pixi run pre-commit run --all-files` before submitting a PR.
- Regenerate the schemas with `pixi run schemas` if necessary.
- The Streamlit app can be run locally with `pixi run app`.

## Related projects

- [`external-deps-build`](https://github.com/rgommers/external-deps-build): CI workflows to
  build popular PyPI packages patched with the necessary `[external]` metadata.
- [`pyproject-external`](https://github.com/jaimergp/pyproject-external): Library and CLI to interact with [PEP 725](https://peps.python.org/pep-0725/) `[external]` metadata.
