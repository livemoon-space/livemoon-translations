# LiveMoon translations

Editable native iPhone/iPad translations for Simplified Chinese (`zh-Hans`), French (`fr`), Spanish (`es`), Japanese (`ja`) and German (`de`). English is the reference language.

The initial catalogue uses Apple on-device translation with editorial terminology corrections. Automated completeness and format checks do not establish native-speaker quality. Astronomy and accessibility review remain open to community improvements.

## Suggest a correction

1. Open your language file in [locales](locales).
2. Find the message key. For symbolic keys, find its English text and context in [source.json](source.json).
3. Edit only the translated text. Keep keys, `%@` / `%lld` placeholders, canonical names and units intact. Reordered arguments must use positional forms such as `%2$lld` and `%1$@`.
4. Submit a pull request describing the visible problem, proposed wording, language/region and relevant astronomy usage. A screenshot helps when text does not fit.
5. Run `python3 validate.py` locally, or wait for the pull-request check.

The files use UTF-8 JSON. Chinese and Japanese have `other` plural forms. French and Spanish have `one`, `many` and `other`; German has `one` and `other`. English source and scientific wire identifiers are maintained by the app team.

## Review and release

Use this as a separate translations-only GitHub repository. The private app source and its Git history remain in their existing repository. Forks and pull requests provide reviewable edits; public wiki editing would allow direct changes to its published text.

Maintain at least three reviewers across the supported languages. For shared administration, use a GitHub organization with at least two owners. The selected `livemoon-space` account is currently a personal account with one repository owner; collaborators can share day-to-day review and merging. [GitHub permission model](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository). Require a language reviewer and an independent integration review, passing `translation-data` checks, dismissal of stale approvals and approval of the latest push. Avoid making one named individual mandatory. Add real reviewer accounts or teams once they have accepted the role; this package does not invent maintainers or grant access.

Protect the default branch and disable force pushes and deletion. Pull-request checks use hosted runners, a read-only token and no repository secrets. They do not publish or deploy. Changes enter the app only through an explicit import of a reviewed, pinned revision, native catalogue validation and an app release.

Keep a versioned release snapshot and checksum. Do not have the app download unreviewed text from a branch or wiki at runtime. A wiki can link to these files and contribution instructions.

The copyright holder has not defined the project licensing model. This package assigns no MIT or other replacement licence to the app, translations, or third-party content. Contribution and redistribution terms must be published by the copyright holder before accepting external contributions.

## Validation

`python3 validate.py` requires only the Python standard library. It checks the source hash, exact message keys, plural forms, argument identity/types, canonical values, empty strings, control characters, links, active markup, literal angles and scientific exponents. These checks cannot determine linguistic correctness; reviewers assess that separately.
