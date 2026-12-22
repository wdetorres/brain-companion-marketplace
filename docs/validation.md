# Package validation

## Version 0.5.0 filing checks

Run `python3 -m unittest discover -s tests -v`. The package tests compare both host manifests, skill hashes, generated custom bundles and the separate V2 and legacy instructions. They check the enabled Inbox-first branch and the existing read-only boundaries. The endpoint override test uses a synthetic address and never connects.

A package check cannot confirm a live filing worker, source collector, effective grant, installed client reload or device sync. Check discovery read-only after authentication. Only test writes on an authorized synthetic instance. Confirm an automatic Inbox delivery by operation, note and search before assessing later filing. Check that a manual stage stays client-owned and that earlier servers omit the unsupported field.

## Historical version 0.3.0 assessment workflow

The four canonical skills and their reference files are copied byte-for-byte from application commit `6f6b97439092fde0c0942d7f6503789ae21f56fc`; `source.json` records the full revision and SHA-256 hashes of all ten distributed files. Both client manifests use `0.3.0`.

Fresh checks passed: all three Python package tests, custom-endpoint generation at `dist/assess-commit-030`, and Claude strict validation of both repository manifests and both generated custom-bundle manifests. The tests cover source hashes, package isolation, manifest agreement, unchanged assets, endpoint validation and non-overwrite behavior. No additional live Jev calls were made.

Deploy the matching backend with `assess_memory` and `undo_memory` before releasing or installing this package. This PR does not change installed client copies, source/action permissions, owner policy or existing scheduler prompts. Actual scheduled pickup, new authenticated client sessions and device sync remain separate rollout checks. The native discovery evidence below applies to the earlier package version; native `0.3.0` inventory and running-client reload were not rechecked here.

## Earlier package evidence


Checked November 2, 2026 with Python 3, Claude Code 2.1.301 and Codex CLI 0.162.1.

## Automated checks

```sh
python3 -m unittest discover -s tests -v
python3 scripts/configure.py --mcp-url https://brain.example.invalid/mcp --output dist/logo-preview-021
claude plugin validate --strict .
claude plugin validate --strict plugins/brain-workflows
claude plugin validate --strict dist/logo-preview-021
claude plugin validate --strict dist/logo-preview-021/plugins/brain-companion
```

Three tests passed covering the unchanged skill snapshot and hosted MCP configuration; exact custom-bundle contents, endpoint override and non-overwrite behavior; malformed/credential-bearing/interpolated endpoint rejection. The checks also verify agreement between client manifests, logo paths, a square PNG and byte-identical assets in the custom bundle. Both catalogs and Claude manifests passed Claude's strict validator. Custom bundles contain only their supplied endpoint, without the hosted default. The synthetic `.invalid` endpoint cannot reach a real Brain.

## Native discovery

Claude's `plugin details` and Codex's app-server `plugin/read` confirmed these inventories in the 0.2.1 source packages. The generated custom catalog was not installed:

| Catalog | Skills | MCP servers | Hooks |
|---|---:|---:|---:|
| Public repository, `brain-workflows` 0.2.1 | 4 | 1 | 0 |
| Generated local catalog, `brain-companion` | 4 | 1 | 0 |

For Claude, inspect with `claude --plugin-dir ./plugins/brain-workflows plugin details brain-workflows` and the equivalent command for `./dist/logo-preview-021/plugins/brain-companion`.

For Codex, use the app-server's `plugin/list` with the catalog's absolute working directory in `cwds`, followed by `plugin/read` with the returned marketplace path and plugin name. Do not install the plugin just to inspect it. The ordinary CLI plugin list does not discover these unregistered repo catalogs without explicit working-directory discovery.

The initial packaging experiment found that adding the newer portable root `plugin.json`/`mcp.json` layout made this installed Codex inspector report zero MCP servers. The compatibility manifests retain an explicit `mcpServers` path. The 0.2.1 Codex manifest adds presentation metadata; native discovery resolves both `logo` and `composerIcon` to the bundled PNG while preserving all four skills and the MCP server. Revisit the newer portable format after target-client checks pass.

The hosted `/mcp` returned `401` without credentials and an OAuth resource-metadata challenge. Resource discovery returned `200`, identified `https://brain.wilsondetorres.com/mcp` and its `/api/auth` authorization server, and advertised the `brain` scope. Source inspection at application commit `f3a8f1c` still shows one pinned Google owner and one vault; packaging does not change that model.

Owner sign-in, consent, authenticated tool calls, Grok Build, ChatGPT/Claude Chat import and hosted writes are not established by package discovery. No hook registration is part of these checks.

## Logo

`plugins/brain-workflows/assets/logo.png` was generated with the built-in image-generation tool and copied unchanged into the package. It is a 1254×1254 PNG with alpha. The README, Claude listing metadata and Codex presentation metadata share this asset. No application-server branding or OAuth behavior changes are included.

Claude's current [manifest reference](https://code.claude.com/docs/en/plugins-reference#directory-listing-fields) says `icon` is directory-listing metadata, ignored by Claude Code at load time. This repository supplies the supported field without claiming that every Claude surface displays it.

<details>
<summary>Generation prompt</summary>

Use case: logo-brand. Create ONE finished, premium app icon for Brain Companion, a personal second brain that links memories and knowledge. This is an actual small marketplace/plugin icon, not a mockup or presentation. Square 1024x1024 canvas. A charcoal (#191919) rounded-square tile with a generous corner radius, nearly filling the canvas, transparent outside its rounded corners. Center one original off-white (#F6F4EE) abstract brain / connected-memory symbol: two elegantly balanced rounded brain lobes formed from a few bold continuous paths, with two or three integrated circular connection nodes. The silhouette must feel warm, clear and memorable, not medical or mechanical. Subtle negative-space connection between the halves communicates a companion and linked memories. Simple confident geometry, thick even strokes, optical balance, ample interior breathing room, instantly legible at 32px. Existing product identity is monochrome with a charcoal tile and connected circular nodes; build on that visual language. Perfectly flat 2D vector-like artwork, crisp edges. No words, no letters, no text, no tiny details, no sparkles, no gradients, no shadows, no glow, no 3D, no ornamental border. Show only the one icon.

</details>
