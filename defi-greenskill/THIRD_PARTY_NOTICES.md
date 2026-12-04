# Third-party notices

GreenSkill's code, rules, references and documentation are original work under the MIT license.
Nothing from the projects below is vendored or copied; the table states how each is used.

| Component | License (verified) | How GreenSkill uses it |
|---|---|---|
| [ast-grep](https://github.com/ast-grep/ast-grep) `@ast-grep/cli` | MIT | External executable, installed by the user (npm/pip/cargo) and invoked as a separate process. Not bundled. |
| [tree-sitter](https://github.com/tree-sitter/tree-sitter) grammars | MIT | Used indirectly through ast-grep. |
| [creedengo rules specifications](https://github.com/green-code-initiative/creedengo-rules-specifications), creedengo-csharp/-python/-java/-javascript/-php | GPL-3.0 | **Conceptual inspiration only.** Rules whose idea matches a creedengo rule cite it in `metadata.concept` (e.g. GCI72, GCI75, GCI91). Detection logic, rule YAML and explanatory text are independently written; no GPL code or text is copied or distributed. |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) (performance-optimization) | MIT | Workflow ideas studied (measure → fix → verify, "neutral is a revert", rationalisation table). Text rewritten, not copied. |
| [wieslawsoltes/Performance-Skill](https://github.com/wieslawsoltes/Performance-Skill) | MIT (per repository page) | Ideas studied (evidence-first workflow, invalid-conclusion list). Not copied. |
| [PaulPerigault/design-system encre-greenops skill](https://github.com/PaulPerigault/design-system) | MIT | Ideas studied (units, "unknown" rather than zero, labelled estimates). Not copied. |
| [Agent Skills specification](https://agentskills.io/specification) / `skills-ref` validator | not verified (see repository) | Format followed; the `skills-ref` validator is used during development only, not distributed. |
| Microsoft .NET SDK | MIT | Only to build/measure the C# demo; not distributed. |
| Python standard library, Node.js | PSF / MIT | Runtime of the scripts / demos. |
| PyYAML, pytest | MIT | Development-time tests only. |
| psutil (optional) | BSD-3-Clause | Optional, only for the machine fingerprint; measurements use OS APIs directly. |

Microsoft code-analysis rule identifiers (CA1827, CA1869, …) are cited as references to public documentation only.
