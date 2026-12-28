# Multi-Agent MCP for macOS downloads

[Source code](https://github.com/ReuKingMata/multi-agent-mcp-mac/tree/5b4479a9a64e24f762c05a98d3d067c03327fa37) · [Release notes](https://github.com/ReuKingMata/multi-agent-mcp-mac/releases/tag/v1.0.0) · [Installation](https://github.com/ReuKingMata/multi-agent-mcp-mac/blob/5b4479a9a64e24f762c05a98d3d067c03327fa37/README.md#macos) · [简体中文](https://github.com/ReuKingMata/multi-agent-mcp-mac/blob/5b4479a9a64e24f762c05a98d3d067c03327fa37/README.zh-CN.md)

## v1.0.0 for Apple Silicon

Download [Multi-Agent-MCP-v1.0.0-macos-arm64.zip](https://github.com/ReuKingMata/multi-agent-mcp-mac/raw/refs/heads/downloads/Multi-Agent-MCP-v1.0.0-macos-arm64.zip) and its [checksum](https://github.com/ReuKingMata/multi-agent-mcp-mac/raw/refs/heads/downloads/Multi-Agent-MCP-v1.0.0-macos-arm64.zip.sha256) to the same folder. In Terminal, run the following command from that folder.

```sh
shasum -a 256 -c Multi-Agent-MCP-v1.0.0-macos-arm64.zip.sha256
```

The ZIP contains an ad hoc signed app without Apple notarization. It requires macOS 12.3 or later, Python, Git and a configured worker. If macOS blocks the download, review and build the source locally.

The default branch contains the source. This branch stores published binaries and their checksums.
