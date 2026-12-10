# AI Agent Skills

A curated collection of reusable `SKILL.md` workflows for AI coding agents (**Claude Code**, **Antigravity**, **Cursor**, **Codex**, and any agent supporting the open `SKILL.md` standard).

Each skill bundles practical engineering checklists, guardrails, and step-by-step workflows so your agent follows consistent habits instead of improvising from scratch.

## Included Skills

| Skill | Focus | When to Use |
| :--- | :--- | :--- |
| [`surgical-dev-workflow`](skills/surgical-dev-workflow/SKILL.md) | Engineering discipline | Clarifying ambiguous requirements, keeping diffs minimal, and avoiding over-engineering. |
| [`ui-craft-antislop`](skills/ui-craft-antislop/SKILL.md) | Frontend & UI design | Building or restyling web apps and dashboards with cohesive design tokens (`DESIGN.md` / `PRODUCT.md`). |
| [`browser-qa-verifier`](skills/browser-qa-verifier/SKILL.md) | End-to-end UI testing | Verifying rendered pages, forms, console errors, and layout in a real browser after frontend edits. |
| [`security-predeploy-audit`](skills/security-predeploy-audit/SKILL.md) | Security & supply chain | Auditing secrets, npm/package lockfiles, auth/API boundaries, and pre-deploy readiness. |
| [`project-memory-mapper`](skills/project-memory-mapper/SKILL.md) | Codebase mapping | Navigating large multi-module repos (with Graphify when present), keeping markdown memory notes, and checking framework docs. |
| [`replica-mvp-architect`](skills/replica-mvp-architect/SKILL.md) | Rapid MVP scoping | Breaking down reference products (Recon -> Architect -> Build) and stress-testing technical plans. |
| [`clean-prose-humanizer`](skills/clean-prose-humanizer/SKILL.md) | Technical & UX writing | Editing READMEs, docs, PRDs, and microcopy so text sounds direct and free of stock AI clichés. |
| [`content-motion-studio`](skills/content-motion-studio/SKILL.md) | Short-form & motion | Scripting short-form developer content and building programmatic motion graphics with Remotion. |
| [`caveman-mode`](skills/caveman-mode/SKILL.md) | Token compression | Opt-in ultra-concise telegraphic mode for rapid debugging, short commits, PR reviews, and memory compression. |
| [`skripsi-architect-playbook`](skills/skripsi-architect-playbook/SKILL.md) | Academic thesis drafting | Writing or revising quantitative thesis chapters (BAB I–V) per micro-block using structural slot-filling and lexical cohesion. |
| [`skripsi-mendeley-architect`](skills/skripsi-mendeley-architect/SKILL.md) | Thesis citations & Word XML | Drafting academic sections with PDF page verification and injecting live Mendeley Cite v3 XML citations into `.docx`. |
| [`word-feb-unj-layout`](skills/word-feb-unj-layout/SKILL.md) | Word `.docx` formatting | Formatting thesis documents to FEB UNJ guidelines (section breaks, multilevel headings, OMML equations, academic tables, captions). |
| [`openalex-bib-finder`](skills/openalex-bib-finder/SKILL.md) | Literature search & BibTeX | Querying OpenAlex API (no API key) with year/citation/OA filters and exporting clean `.bib` files for Mendeley, Zotero, or LaTeX. |

## Installation

### Option 1: Installer Script

**Windows (PowerShell):**
```powershell
git clone https://github.com/YafiTiara/ai-agent-skills.git
cd ai-agent-skills
.\install.ps1 -Target claude      # or: antigravity, cursor, agents, all
```

**macOS / Linux (Bash):**
```bash
git clone https://github.com/YafiTiara/ai-agent-skills.git
cd ai-agent-skills
chmod +x install.sh
./install.sh --target claude     # or: antigravity, cursor, agents, all
```

### Option 2: Manual Copy

Copy any folder from `skills/` (or all of them) into your agent's skills directory:

- **Claude Code:** `~/.claude/skills/`
- **Antigravity:** `~/.gemini/config/skills/`
- **Cursor:** `~/.cursor/skills/`
- **Generic / Project-local:** `<your-project>/.agents/skills/`

## Structure

Each skill lives in its own directory with a `SKILL.md` file containing YAML frontmatter (`name`, `description`) and markdown instructions:

```text
skills/
├── browser-qa-verifier/SKILL.md
├── caveman-mode/SKILL.md
├── clean-prose-humanizer/SKILL.md
├── content-motion-studio/SKILL.md
├── project-memory-mapper/SKILL.md
├── openalex-bib-finder/
│   ├── SKILL.md
│   └── scripts/
├── replica-mvp-architect/SKILL.md
├── security-predeploy-audit/SKILL.md
├── skripsi-architect-playbook/
│   ├── SKILL.md
│   └── references/
├── skripsi-mendeley-architect/
│   ├── SKILL.md
│   └── scripts/
├── surgical-dev-workflow/SKILL.md
├── ui-craft-antislop/SKILL.md
└── word-feb-unj-layout/
    ├── SKILL.md
    └── scripts/
```

## Contributing & Credits

These skills synthesize and adapt practical workflows shared across the developer community (including surgical coding practices, design-token-first UI systems, supply-chain security checklists, and browser QA patterns).

Pull requests and improvements to existing skills are welcome.

## License

[MIT](LICENSE)
