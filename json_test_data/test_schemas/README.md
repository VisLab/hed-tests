# Test schemas

Test-only HED schema libraries used by the JSON test suite, primarily by the
schema-loading tests in
`validation_test_data/SCHEMA_LOAD_FAILED.json` and
`validation_test_data/TAG_NAMESPACE_PREFIX_INVALID.json`. These libraries are
not released through hed-schemas and must never be published to the HED
schema repositories; they exist so the suite can exercise every
schema-combination rule with fully controlled vocabularies.

## Loading convention (for validator implementers)

Test cases keep plain version strings in their `schema` fields (for example
`["8.5.0", "testconflict_2.0.0"]`, prefixed forms included) because the tests are
about version-string and namespace-group semantics. Runners resolve those version
strings against the flat folder `json_test_data/test_schemas/hedxml/` as a
local schema directory instead of the released-schema repositories. The
folder contains every merged library version plus the vendored standard
schemas, under the standard cache-convention file names
(`HED_<library>_<version>.xml`, `HED<version>.xml`), so a whole namespace group
resolves against this single directory and no network access is needed.

In hed-python this is exactly:

```python
from hed.schema import load_schema_version

schema = load_schema_version(versions, xml_folder="json_test_data/test_schemas/hedxml")
```

Validators that bundle their schemas (for example hed-javascript) implement
the same rule: resolve every version string in a test's `schema` list against
this folder by cache-convention file name.

## Layout

- `hedxml/` - flat, load-ready: all merged library XML plus the vendored
  standard schemas. This is the only folder runners need.
- `<library>/hedwiki/` - hand-edited unmerged `.mediawiki` sources, the
  source of truth for each library.
- `<library>/hedxml_unmerged/` - generated unmerged XML.
- Hand-maintained versions - testaux 1.3.0, testaux 1.4.0, testclash
  28.0.0, and testdamage 1.1.0 through 1.4.0 are listed in
  `HAND_MAINTAINED` in
  `src/scripts/convert_test_schemas.py`, which does not regenerate their
  XML: each is a schema that must not load, or a merged file that a save
  never writes, so loading its source and saving it cannot make it. Their
  `.mediawiki` sources stay; after editing one, edit both XML files to
  match. The sources of the testdamage versions do not have the defects of
  their XML files, which only XML can have.
- `manifest.json` - machine-readable inventory: libraries, versions, each
  version's `withStandard` partner, and the hed-schemas commit each vendored
  standard snapshot came from.

## The libraries

- **testconflict** - the primary, semver-clean library: every
  version-to-version change follows the semantic versioning rules in the HED
  specification (section 3.1.3). Unpartnered 1.x versions and 2.x versions
  partnered with standard schema 8.5.0.
- **testclash** - the conflict companion: each version carries the constant
  `Clash-tag` scaffold plus at most one probe element shared with another
  library, identical except for one controlled difference. Versions 1.0.0
  through 12.0.0 probe tag elements shared with testconflict 2.x (attribute
  value, description, ancestor path, placeholder child, rooted anchor, or a
  shared-hierarchy variation); versions 13.0.0 through 20.0.0 probe auxiliary
  elements shared with testaux 1.0.0 (unit class, unit, unit modifier, value
  class, or schema attribute; 20.0.0 lists a testaux unit in another unit
  class); version 21.0.0 probes a `Shared-item` that differs from
  testconflict's only in its `hedId`; versions 22.0.0 through 25.0.0 probe
  the rows of the extra sections of testaux 1.2.0 (22.0.0 has identical
  copies of its Sources, Prefixes, and External annotations rows; 23.0.0,
  24.0.0, and 25.0.0 each have one row with the same key and other
  contents); version 26.0.0 writes testaux 1.0.0's unit class `auxUnits` as
  `AuxUnits`, which is the same name; version 27.0.0 copies testconflict's
  `Attribute-item` with its `suggestedTag` value written `OBJECT-ONE`, the
  same tag as `Object-one`; version 28.0.0 has a Sources row `Original`,
  the key of a row of the standard schema partner, which testaux 1.3.0
  repeats with another link; version 29.0.0 has the Sources row
  `TESTAUX-SOURCE`, the key of testaux 1.2.0's `Testaux-source` written in
  other case, with another link; version 30.0.0 has the three extra-section
  rows of testaux 1.2.0 with their keys written in other case
  (`TESTAUX-SOURCE`, `TX:`, `TX:` `AUXTHING`) and the same contents. One
  conflict per version, so each load test isolates a single rule.
- **testminimal** - a third library name with an unchanging vocabulary:
  unpartnered 1.0.0, 2.0.0 partnered with 8.4.0, and 2.1.0 partnered with
  8.5.0, for the mismatched-partner and multi-library cases.
- **testaux** - the auxiliary-items library. Version 1.0.0, partnered
  with 8.5.0, declares one auxiliary element of each type (unit class
  `auxUnits` with units `auxunit` and `bigauxunit`, unit modifier
  `auxMod`, value class `auxClass`, schema attribute `auxAttribute`) plus
  the tags `Aux-measure` and `Aux-value` that use them, so the
  auxiliary-section merge rules have controlled probes. The testclash
  13.0.0+ versions carry probe copies of these elements. Version 1.1.0,
  also partnered with 8.5.0 (minor change), deprecates `bigauxunit` and
  `auxMod` (`deprecatedFrom=1.0.0`) and adds the SI unit `auxsiunit` for
  `auxMod` to modify; it is used by the ELEMENT_DEPRECATED case
  `element-deprecated-unit`, because no released standard schema has a
  deprecated unit modifier that an annotation can use. Version
  1.2.0, also partnered with 8.5.0 (minor change), adds one row to each
  extra section (the source `Testaux-source`, the prefix `tx:`, and the
  external annotation `tx:` `auxThing`), because no other test schema has
  such rows; the SCHEMA_LOAD_FAILED cases `extra-rows-*` pair it with
  testclash 22.0.0 through 25.0.0. Version 1.3.0, also partnered with
  8.5.0 (minor change), adds the Sources row `Original` with another link:
  its key is the key of a row of the standard schema partner, and a library
  row with a partner key must have the partner row's contents, so it does
  not load. The SCHEMA_LOAD_FAILED cases
  `extra-rows-partner-key-other-contents-*` load it alone and with
  testclash 28.0.0, which repeats the same key with a third link. Version
  1.4.0 (minor change) is a copy of 1.0.0 whose merged file's copy of the
  standard tag `Sensory-event` has another description; it loads, alone
  and with 8.5.0 listed, in the SCHEMA_LOAD_FAILED cases
  `merged-file-changed-partner-copy-*`. Both versions are hand-maintained.
- **testinherit** - the inherited-attributes library. Version 1.0.0,
  partnered with 8.5.0, has under its scaffold tag `Inherit-item` the
  tag `Uniq-thing` (`unique`) with child `Uniq-child` and the sibling
  `Uniq-thing-other`, whose name begins with the name of the unique tag,
  and the tags `Top-thing` (`topLevelTagGroup`) with child `Top-child`
  and `Top-other` (`topLevelTagGroup`). It is used by the TAG_NOT_UNIQUE
  case `tag-not-unique-descendant` and the TAG_GROUP_ERROR cases
  `tag-group-error-inherited-not-top-level` and
  `tag-group-error-multiple-top-level-tags-inherited`, because no
  released schema has a `unique` or `topLevelTagGroup` tag with a child
  other than a placeholder. Version 1.1.0 (minor change) adds
  `Need-child` (`requireChild`, `extensionAllowed`) with child
  `Need-child-one` and `Need-closed` (`requireChild` only) with child
  `Need-closed-one`, for the TAG_REQUIRES_CHILD case
  `tag-requires-child-no-placeholder` and the TAG_EXTENSION_INVALID case
  `tag-extension-invalid-require-child`, because no released standard
  schema has `requireChild` on a tag without a `#` child.

- **testdamage** - the damaged-file library: a small unpartnered schema
  (`Damage-tag` with children `Damage-one` and `Damage-two`) whose later
  versions are XML files with one defect each, for the SCHEMA_LOAD_FAILED
  cases `xml-*`. Version 1.0.0 has no defect and loads. In 1.1.0 the root
  element is `HEDX`; in 1.2.0 the `<name>` of the node `Damage-two` is empty;
  in 1.3.0 the `<name>` of the attribute `suggestedTag` of `Damage-tag` is
  empty; in 1.4.0 the node `Damage-two` has no `<name>`. None of the four
  loads, and all four are hand-maintained.

Each version's prologue states its role and the semver level of its change
from the predecessor.

Every test schema source passes schema validation (hed-python
`check_compliance`) except these, each by design: testaux 1.1.0 and 1.2.0
report SCHEMA_DEPRECATION_ERROR for `deprecatedFrom=1.0.0`, because a test
library has no released version for the value to name; testclash 27.0.0
reports SCHEMA_ATTRIBUTE_VALUE_INVALID for `suggestedTag=OBJECT-ONE`, as its
prologue explains; and testaux 1.3.0 and testclash 28.0.0 do not load. The
testdamage sources pass; the XML files of testdamage 1.1.0 through 1.4.0 do
not load.

The merged inline schemas of
`schema_test_data/SCHEMA_LIBRARY_INVALID.json` are reduced on purpose, to keep
the file small and its tests fast: each holds only a few of the standard items
of 8.5.0. A merged library schema that leaves out items of its standard schema
partner loads, but it is not compliant (SCHEMA_LIBRARY_INVALID). These cases do
not test that rule: a schema under `passes` there has no issue other than the
items it leaves out. Do not fill these schemas out, and do not treat them as a
defect of the tests. Each item a reduced schema holds is an exact copy of the
8.5.0 item, without the attributes that the reduced schema does not define
(such as `hedId` and `suggestedTag`), unless the difference is what the case
tests. hed-python `check_compliance` reports an item that differs, and not the
items that are left out. It also reports the changed `Sensory-event` in the
merged file of testaux 1.4.0, by design.

## Vendored standard schemas

`hedxml/HED8.0.0.xml` through `hedxml/HED8.5.0.xml` (all released) are vendored
copies from hed-standard/hed-schemas so schema loading is fully hermetic; their
source commits are recorded in `manifest.json`. Every standard version a test
case names has a copy here, so a runner never needs a validator's bundled
schemas or the network. Until the 8.5.0 release
(2026-10) the 8.5.0 copy was a prerelease snapshot; the released file differs
from it only in the 44 `hedId` values assigned at release.

## Regeneration

The `.mediawiki` sources are the editable source of truth. After editing
one, regenerate and commit the XML together with the edit; the pre-commit hook
and CI run `regenerate.py --check`, which fails when a committed generated
file is stale:

```bash
python src/scripts/convert_test_schemas.py
```

To update the vendored standard snapshots from a local hed-schemas checkout
(for example when a vendored prerelease changes or is released):

```bash
python src/scripts/convert_test_schemas.py --refresh --hed-schemas <path-to-hed-schemas>
python src/scripts/regenerate.py
```

What `--refresh` does, and what to check before running it:

- `--hed-schemas` is the path of a local clone of hed-standard/hed-schemas.
  Nothing is fetched from the network.
- For each entry in `VENDORED_STANDARDS` at the top of the script (today
  `standard_schema/hedxml/HED8.5.0.xml` down to
  `standard_schema/hedxml/HED8.0.0.xml`) it copies the **XML** file from that
  clone over `hedxml/<file>`. It does not read the mediawiki, so hed-schemas
  must have regenerated its XML from the mediawiki first.
- It records, in `manifest.json`, the last commit in that clone that touched
  the source path (`git log -1 -- <source_path>`). Run it with the clone on
  hed-schemas `main` after the change has merged; a refresh from an unmerged
  branch records a commit that is not on `main`.
- It then rebuilds every merged library XML in `hedxml/` against the new
  partner, which is why many `HED_<library>_<version>.xml` files change.
- `regenerate.py` afterwards keeps the consolidated JSON and the docs in step,
  so the pre-commit `regenerate.py --check` passes.

The script also verifies that no library tag name exists in that library's
standard schema partner (spec SCHEMA_LIBRARY_INVALID reason i), so edits
cannot introduce a partner collision silently.

## Consequences for validators

A validator pins this repository (hed-python as the `spec_tests/hed-tests`
submodule; hed-javascript by commit). A test case that needs something only a
newer snapshot has (for example `units-invalid-any-units` needs the `Quantity`
tag and the `anyUnits` unit class that 8.5.0 introduced) fails on a validator
whose pin predates the refresh. The validator either bumps its pin or skips the
case by name until it does; hed-python keeps such skips, with the reason, in
`spec_tests/test_errors.py`.
