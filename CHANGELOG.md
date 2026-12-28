# Changelog

## [1.0.0](https://github.com/ReuKingMata/multi-agent-mcp-mac/releases/tag/v1.0.0) · macOS

The first macOS release is based on [RyanQuin7846/multi-agent-mcp at 9411cef](https://github.com/RyanQuin7846/multi-agent-mcp/commit/9411ceff995c9aded8f550dbad1f7218f9c6f043). The original [MIT license](LICENSE) is preserved.

### Desktop

- Run Agent Monitor in a Swift and WebKit window. The app starts a private MCP process over standard input and output.
- Pick a worker, project folder, model and access level. New tasks default to read-only. Review results, request another round in a resumable session, and sign off.
- Inspect recent token totals and reported costs. Unknown costs are excluded and the number of priced tasks is shown.
- Recognize weekly-only Codex quotas by their actual duration. Refreshing the Mac monitor does not submit a Claude prompt.

### CLI and integration

- Use `bin/magent` to launch MCP, print configuration, check worker availability and inspect statistics.
- Discover Homebrew and app-bundled CLIs from the minimal PATH used by Finder. Store task history outside the app bundle.
- Build from source and exercise the app, simulated workers and terminal tools with the macOS scripts documented in the [README](README.md#macos).

### Compatibility

- The prebuilt app targets Apple silicon and macOS 12.3 or later. It was tested on macOS 26.5.2. An installed Python interpreter, Git and at least one configured worker are required for task dispatch.
- The build is ad hoc signed and has no Apple notarization. If macOS blocks a downloaded app, review the source and build locally.
- Workflow tests use simulated providers. The live check covered Codex quota retrieval. Actual provider availability, models and billing depend on the user's account.
