// WKWebView memory probe: loads a URL at a phone-sized viewport (device scale override),
// runs a timeline of JS steps and samples the WebContent (and GPU, if any) process footprint.
// usage: wkmem <url> <width> <height> <scale> <steps-json-file> <out-json>
import AppKit
import WebKit

let args = CommandLine.arguments
let url = URL(string: args[1])!
let W = CGFloat(Double(args[2])!), H = CGFloat(Double(args[3])!), S = Double(args[4])!
let steps = try! JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: args[5]))) as! [[String: Any]]
let outPath = args[6]

// footprint total plus its largest categories, so an excursion names its own bucket (IOSurface = decoded images,
// IOAccelerator = GL textures, JS VM Gigacage = typed arrays / audio, CoreAnimation = layers)
func footprintInfo(_ pid: Int32) -> (Double, [String]) {
    let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/footprint")
    p.arguments = ["-p", String(pid)]
    let pipe = Pipe(); p.standardOutput = pipe; p.standardError = Pipe()
    try? p.run(); p.waitUntilExit()
    let s = String(data: pipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    var total = -1.0
    var top: [String] = []
    var inTable = false
    for line in s.split(separator: "\n") {
        let l = line.trimmingCharacters(in: .whitespaces)
        if l.contains("Footprint:") {
            let parts = l.split(separator: " ").map(String.init)
            if let i = parts.firstIndex(where: { $0.hasSuffix("Footprint:") }), i + 2 < parts.count, let v = Double(parts[i + 1]) {
                let unit = parts[i + 2]
                total = unit.hasPrefix("GB") ? v * 1024 : unit.hasPrefix("KB") ? v / 1024 : v
            }
        } else if l.hasPrefix("---") { inTable = true
        } else if inTable, top.count < 6, !l.isEmpty {
            // "399 MB  0 B  0 B  392  IOSurface (graphics)": size, clean, reclaimable, regions, category -> "399 MB IOSurface (graphics)"
            let cols = l.split(separator: " ", omittingEmptySubsequences: true).map(String.init)
            if cols.count >= 8 { top.append(cols[0] + " " + cols[1] + " " + cols[7...].joined(separator: " ")) }
        }
    }
    return (total, top)
}
func footprintMB(_ pid: Int32) -> Double { footprintInfo(pid).0 }

func gpuPids() -> [Int32] {
    let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/pgrep")
    p.arguments = ["-f", "com.apple.WebKit.GPU"]
    let pipe = Pipe(); p.standardOutput = pipe
    try? p.run(); p.waitUntilExit()
    let s = String(data: pipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    return s.split(separator: "\n").compactMap { Int32($0) }
}

class D: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate {
    var win: NSWindow!
    var web: WKWebView!
    var log: [[String: Any]] = []
    let t0 = Date()
    var gpuBefore: Set<Int32> = []

    func applicationDidFinishLaunching(_ n: Notification) {
        gpuBefore = Set(gpuPids())
        let cfg = WKWebViewConfiguration()
        cfg.mediaTypesRequiringUserActionForPlayback = []
        web = WKWebView(frame: NSRect(x: 0, y: 0, width: W, height: H), configuration: cfg)
        let sel = NSSelectorFromString("_setOverrideDeviceScaleFactor:")
        if web.responds(to: sel), let m = class_getInstanceMethod(WKWebView.self, sel) {
            typealias F = @convention(c) (AnyObject, Selector, CGFloat) -> Void
            unsafeBitCast(method_getImplementation(m), to: F.self)(web, sel, CGFloat(S)); print("scale override \(S)")
        } else { print("no scale override; backing scale \(NSScreen.main?.backingScaleFactor ?? 0)") }
        web.navigationDelegate = self
        web.uiDelegate = self
        win = NSWindow(contentRect: NSRect(x: 40, y: 40, width: W, height: H), styleMask: [.titled], backing: .buffered, defer: false)
        win.contentView = web
        win.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        web.load(URLRequest(url: url))
        run(0)
    }

    func pid() -> Int32 { (web.value(forKey: "_webProcessIdentifier") as? NSNumber)?.int32Value ?? -1 }

    func dump(_ label: String) {
        let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/footprint")
        p.arguments = ["-p", String(pid())]
        let pipe = Pipe(); p.standardOutput = pipe; p.standardError = Pipe()
        try? p.run(); p.waitUntilExit()
        let d = pipe.fileHandleForReading.readDataToEndOfFile()
        try? d.write(to: URL(fileURLWithPath: outPath + "." + label + ".footprint.txt"))
    }
    func sample(_ label: String, _ extra: Any?) {
        if label.hasPrefix("dump") { dump(label) }
        let (wc, top) = footprintInfo(pid())
        let newGpu = gpuPids().filter { !gpuBefore.contains($0) }
        let gpu = newGpu.map { footprintMB($0) }.reduce(0, +)
        let t = Date().timeIntervalSince(t0)
        var row: [String: Any] = ["t": (t * 10).rounded() / 10, "label": label, "webContentMB": wc, "gpuMB": gpu, "top": top]
        if let e = extra { row["js"] = e }
        log.append(row)
        print(String(format: "%6.1fs %-26@ WC %7.1f MB  GPU %7.1f MB  %@", t, label as NSString, wc, gpu, String(describing: extra ?? "")))
        fflush(stdout)
    }

    func run(_ i: Int) {
        if i >= steps.count {
            let d = try! JSONSerialization.data(withJSONObject: log, options: [.prettyPrinted])
            try! d.write(to: URL(fileURLWithPath: outPath))
            NSApp.terminate(nil); return
        }
        let st = steps[i]
        // "at" is a schedule, but each gap is kept from the end of the previous step: a footprint sample can take
        // seconds under memory pressure, and an absolute clock would then fire spins on top of each other.
        let at = st["at"] as! Double
        let prevAt = i > 0 ? (steps[i - 1]["at"] as! Double) : 0
        let wait = max(0, at - prevAt)
        DispatchQueue.main.asyncAfter(deadline: .now() + wait) {
            let label = st["label"] as? String ?? "step\(i)"
            if let js = st["js"] as? String {
                self.web.evaluateJavaScript(js) { r, e in
                    if st["sample"] as? Bool ?? false { self.sample(label, r ?? e.map { "\($0)" }) }
                    self.run(i + 1)
                }
            } else if st["gc"] as? Bool ?? false {
                // collect JS garbage first (WebKit testing SPI), so the sample is what the page really holds:
                // garbage from the last spin swings the raw number by ±200 MB between identical runs
                let sel = NSSelectorFromString("_garbageCollectJavaScriptObjectsForTesting")
                let pool = self.web.configuration.processPool
                if pool.responds(to: sel) { _ = pool.perform(sel) }
                DispatchQueue.main.asyncAfter(deadline: .now() + 2.5) {
                    self.sample(label, nil)
                    self.run(i + 1)
                }
            } else if let snap = st["snap"] as? String {
                // what the phone-sized page actually shows (WebGL canvas included), for the visual half of the check
                self.web.takeSnapshot(with: WKSnapshotConfiguration()) { img, err in
                    if let img = img, let tiff = img.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff),
                       let png = rep.representation(using: .png, properties: [:]) {
                        try? png.write(to: URL(fileURLWithPath: snap))
                        print(String(format: "%6.1fs snapshot %@", Date().timeIntervalSince(self.t0), snap))
                    } else { print("snapshot failed: \(String(describing: err))") }
                    self.run(i + 1)
                }
            } else if let key = st["key"] as? String {
                // real key event through AppKit so the page sees a trusted keydown
                let shift = st["shift"] as? Bool ?? false
                let flags: NSEvent.ModifierFlags = shift ? [.shift] : []
                let code = UInt16(st["code"] as? Int ?? 0)
                for type in [NSEvent.EventType.keyDown, .keyUp] {
                    if let ev = NSEvent.keyEvent(with: type, location: .zero, modifierFlags: flags, timestamp: 0, windowNumber: self.win.windowNumber, context: nil, characters: key, charactersIgnoringModifiers: key.lowercased(), isARepeat: false, keyCode: code) {
                        self.win.makeFirstResponder(self.web)
                        self.web.keyDown(with: ev)
                        if type == .keyUp { self.web.keyUp(with: ev) }
                    }
                }
                if st["sample"] as? Bool ?? false { self.sample(label, nil) }
                self.run(i + 1)
            } else {
                self.sample(label, nil)
                self.run(i + 1)
            }
        }
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.regular)
let d = D()
app.delegate = d
app.run()
