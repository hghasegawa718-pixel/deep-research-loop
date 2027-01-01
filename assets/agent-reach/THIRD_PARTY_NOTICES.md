# Bundled social-reader components

The Deep Research Loop Work plugin redistributes the following release
artifacts for deterministic installation. The active Agent Reach 1.6.3 wheel is the unmodified upstream release. The historical 1.6.1 wheel carries a local
transport patch: the Web channel prefers the officially documented Jina
Reader China mirror and fails back to the global endpoint only on transport
errors. Their licenses remain in
their respective wheels, archives, or package directories.

| Component | Version | Upstream | License |
| --- | --- | --- | --- |
| Agent Reach | 1.6.3 (active); 1.6.1 (historical local Jina endpoint patch) | https://github.com/Panniantong/Agent-Reach | MIT |
| CloakBrowser Python package | 0.6.3 | https://pypi.org/project/cloakbrowser/0.6.3/ | MIT |
| Playwright Python | 1.53.0 | https://pypi.org/project/playwright/1.53.0/ | Apache-2.0 |
| Playwright JavaScript packages | Codex 26.1111 runtime | https://github.com/microsoft/playwright | Apache-2.0 |
| OpenCLI | 1.8.7 | https://github.com/jackwener/OpenCLI | Apache-2.0 |
| OpenCLI browser extension | 1.0.27 | https://github.com/jackwener/OpenCLI | Apache-2.0 |
| omkarcloud/tiktok-scraper signer | 1.0 (commit 127209e8) | https://github.com/omkarcloud/tiktok-scraper | MIT |
| aiotieba | 4.8.4 | https://github.com/lumina37/aiotieba | Unlicense |
| Node.js | 26.9.0 | https://nodejs.org/dist/v26.9.0/ | MIT and bundled third-party notices |
| FFmpeg / ffprobe | 9.0.2-full_build | https://github.com/FFmpeg/FFmpeg/commit/946fcce07b | GPL-3.0 |

Python wheels for transitive dependencies remain unmodified and carry their
own license metadata. The Windows x64 CloakBrowser archive, a portable Node
runtime, the Playwright browser bridge packages and the FFmpeg minimal archive
are bundled. Their archive names, byte counts and SHA-256 values are recorded in
`browser-manifest.json`. FFmpeg's corresponding source reference is distributed
with the binary archive and recorded in the same manifest.

- curl_cffi 0.17.0 (MIT License) - Chrome TLS impersonation for public search fallback.
