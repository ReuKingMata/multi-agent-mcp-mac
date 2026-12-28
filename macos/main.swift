import Cocoa
import WebKit

// A single private JSON-lines connection per window. The dispatcher may reply out of order.
typealias Object = [String: Any]
typealias Reply = (Any?, String?) -> Void

final class Desktop: NSObject, NSApplicationDelegate, NSWindowDelegate, WKScriptMessageHandlerWithReply, WKNavigationDelegate {
    private let server = Process()
    private let input = Pipe()
    private let output = Pipe()
    private let writes = DispatchQueue(label: "magent.stdin")
    private var pending: [Int: Reply] = [:]
    private var serial = 0
    private var launching = 0
    private var active = Set<String>()
    private var window: NSWindow!
    private var web: WKWebView!
    private var closing = false
    private let smoke = CommandLine.arguments.contains("--smoke-ui")

    func applicationDidFinishLaunching(_ notification: Notification) {
        let menu = NSMenu()
        let app = NSMenu()
        app.addItem(withTitle: "Quit Multi-Agent MCP", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        menu.addItem(withTitle: "", action: nil, keyEquivalent: "").submenu = app
        let edit = NSMenu(title: "Edit")
        for (name, key, action) in [("Undo","z","undo:"), ("Cut","x","cut:"), ("Copy","c","copy:"),
                                    ("Paste","v","paste:"), ("Select All","a","selectAll:")] {
            edit.addItem(withTitle: name, action: Selector(action), keyEquivalent: key)
        }
        menu.addItem(withTitle: "", action: nil, keyEquivalent: "").submenu = edit
        NSApp.mainMenu = menu
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "magent")
        web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = self
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1120, height: 780),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "Multi-Agent MCP"
        window.minSize = NSSize(width: 720, height: 560)
        window.isReleasedWhenClosed = false
        window.delegate = self
        window.contentView = web
        window.center()
        window.makeKeyAndOrderFront(nil)
        if !smoke { NSApp.activate(ignoringOtherApps: true) }
        guard let root = Bundle.main.resourceURL else { return fail("Missing application resources.") }
        do {
            let html = try String(contentsOf: root.appendingPathComponent("desktop.html"), encoding: .utf8)
            server.executableURL = root.appendingPathComponent("bin/magent")
            server.arguments = ["mcp"]
            server.currentDirectoryURL = root
            var env = ProcessInfo.processInfo.environment
            env["MULTI_AGENT_HOST_CLIENT"] = "local"
            env["MULTI_AGENT_COMPACT_MODE"] = "0"
            server.environment = env
            server.standardInput = input
            server.standardOutput = output
            server.standardError = FileHandle.standardError
            try server.run()
            DispatchQueue.global(qos: .userInitiated).async { self.readResponses() }
            rpc("initialize", ["protocolVersion":"2024-11-05", "capabilities":Object(),
                               "clientInfo":["name":"magent-mac","version":"1.0"]]) { _, error in
                if let error = error { return self.fail(error) }
                self.write(["jsonrpc":"2.0", "method":"notifications/initialized"])
                self.web.loadHTMLString(html, baseURL: nil)
            }
            if smoke {
                DispatchQueue.main.asyncAfter(deadline: .now() + 25) { self.fail("UI handshake timed out.") }
            }
        } catch { fail(error.localizedDescription) }
    }

    private func write(_ message: Object) {
        writes.async {
            do {
                var bytes = try JSONSerialization.data(withJSONObject: message)
                bytes.append(10)
                try self.input.fileHandleForWriting.write(contentsOf: bytes)
            } catch { DispatchQueue.main.async { self.fail("Cannot write to the local MCP process.") } }
        }
    }

    private func rpc(_ method: String, _ params: Object, _ reply: @escaping Reply) {
        serial += 1
        pending[serial] = reply
        write(["jsonrpc":"2.0", "method":method, "id":serial, "params":params])
    }

    private func readResponses() {
        var buffer = Data()
        while true {
            let chunk = output.fileHandleForReading.availableData
            if chunk.isEmpty { break }
            buffer.append(chunk)
            while let end = buffer.firstIndex(of: 10) {
                let line = buffer[..<end]
                buffer.removeSubrange(...end)
                guard let json = try? JSONSerialization.jsonObject(with: line) as? Object,
                      let id = json["id"] as? Int else {
                    DispatchQueue.main.async { self.fail("Malformed reply from the local MCP process.") }
                    return
                }
                DispatchQueue.main.async {
                    let error = (json["error"] as? Object)?["message"] as? String
                    self.pending.removeValue(forKey: id)?(json["result"], error)
                }
            }
        }
        DispatchQueue.main.async { self.fail("The dispatcher stopped. Check Python with bin/magent workers, then reopen the app.") }
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        let local = ["about:blank", "about:srcdoc"].contains(action.request.url?.absoluteString ?? "")
        decisionHandler(local ? .allow : .cancel)
    }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage,
                               replyHandler: @escaping Reply) {
        guard message.frameInfo.isMainFrame, let request = message.body as? Object,
              let name = request["name"] as? String else { return replyHandler(nil, "Invalid request.") }
        if name == "folder" {
            let panel = NSOpenPanel()
            panel.canChooseDirectories = true
            panel.canChooseFiles = false
            panel.beginSheetModal(for: window) { result in
                replyHandler(result == .OK ? panel.url?.path ?? "" : "", nil)
            }
            return
        }
        let allowed = ["monitor_snapshot", "monitor_task_detail", "monitor_task_diff", "monitor_ack_task",
                       "monitor_benchmark_detail", "monitor_cancel_task", "agent_doctor", "dispatch_task", "revise_task"]
        guard allowed.contains(name) else { return replyHandler(nil, "Unsupported desktop operation.") }
        let launch = name == "dispatch_task" || name == "revise_task"
        if launch { launching += 1 }
        rpc("tools/call", request) { value, error in
            let details = (value as? Object)?["structuredContent"] as? Object
            if name == "agent_doctor", let workers = details?["workers"] as? [String: Object] {
                // Keep paths and provider credential hints out of the WebView.
                let availability = workers.mapValues { ["available": $0["available"] as? Bool ?? false] }
                return replyHandler(["structuredContent":["workers": availability]], nil)
            }
            if launch {
                self.launching -= 1
                if let id = details?["task_id"] as? String, details?["status"] as? String == "running" {
                    self.active.insert(id)
                    self.watch(id)
                }
            }
            replyHandler(value, error)
        }
    }

    private func watch(_ id: String) {
        rpc("tools/call", ["name":"check_task", "arguments":["task_id":id, "wait_seconds":5]]) { value, _ in
            let task = (value as? Object)?["structuredContent"] as? Object
            if task?["status"] as? String == "running" { self.watch(id) }
            else {
                self.active.remove(id)
                self.web.evaluateJavaScript("void refresh().catch(e => notify(String(e)))", completionHandler: nil)
            }
        }
    }

    // Snapshot only our own WebView, and only during the explicit offline smoke test.
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        guard smoke else { return }
        probe()
    }

    private func probe() {
        web.evaluateJavaScript("document.body.dataset.ready === 'true'") { value, _ in
            if value as? Bool != true {
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { self.probe() }
                return
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) {
                self.web.takeSnapshot(with: nil) { image, _ in
                    guard let data = image?.tiffRepresentation, let bitmap = NSBitmapImageRep(data: data),
                          let png = bitmap.representation(using: .png, properties: [:]) else {
                        return self.fail("Unable to capture the monitor.")
                    }
                    FileHandle.standardOutput.write(png)
                    NSApp.terminate(nil)
                }
            }
        }
    }

    private func fail(_ text: String) {
        if closing { return }
        closing = true
        if smoke {
            FileHandle.standardError.write(Data((text + "\n").utf8))
            exit(1)
        }
        let alert = NSAlert()
        alert.messageText = "Multi-Agent MCP"
        alert.informativeText = text
        alert.runModal()
        NSApp.terminate(nil)
    }

    private func canQuit() -> Bool {
        if closing || (launching == 0 && active.isEmpty) { return true }
        let alert = NSAlert()
        alert.messageText = "Tasks are still running"
        alert.informativeText = "Wait for them to finish or cancel them in the monitor before quitting."
        alert.runModal()
        return false
    }

    func windowShouldClose(_ sender: NSWindow) -> Bool { canQuit() }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        canQuit() ? .terminateNow : .terminateCancel
    }
    func applicationWillTerminate(_ notification: Notification) {
        closing = true
        try? input.fileHandleForWriting.close()
    }
}

signal(SIGPIPE, SIG_IGN)
let desktop = Desktop()
let app = NSApplication.shared
app.setActivationPolicy(.regular)
app.delegate = desktop
app.run()
