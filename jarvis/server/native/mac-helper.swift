// Mouse, keyboard and window information for TajJarvis. Compiled on the owner's Mac on first use.
// macOS asks for two permissions on behalf of the app that started the server (usually Terminal):
// Screen Recording and Accessibility.
import AppKit
import ApplicationServices
import CoreGraphics
import Foundation

func fail(_ message: String) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(1)
}

func printJSON(_ value: [String: Any]) {
    let data = try! JSONSerialization.data(withJSONObject: value)
    print(String(data: data, encoding: .utf8)!)
}

let args = Array(CommandLine.arguments.dropFirst())
guard let command = args.first else { fail("no command") }

func number(_ index: Int) -> Double {
    guard index < args.count, let value = Double(args[index]) else { fail("argument \(index) must be a number") }
    return value
}

func text(_ index: Int) -> String {
    guard index < args.count else { fail("missing argument \(index)") }
    return args[index]
}

func pause(_ milliseconds: UInt32) { usleep(milliseconds * 1000) }

let modifierFlags: [String: CGEventFlags] = [
    "shift": .maskShift, "ctrl": .maskControl, "control": .maskControl,
    "alt": .maskAlternate, "option": .maskAlternate, "opt": .maskAlternate,
    "super": .maskCommand, "cmd": .maskCommand, "command": .maskCommand, "meta": .maskCommand, "win": .maskCommand,
]

func flags(_ combo: String) -> CGEventFlags {
    var result: CGEventFlags = []
    for part in combo.lowercased().split(separator: "+") {
        guard let flag = modifierFlags[String(part)] else { fail("unknown modifier: \(part)") }
        result.insert(flag)
    }
    return result
}

let keyCodes: [String: CGKeyCode] = [
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17,
    "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "equal": 24, "9": 25, "7": 26, "-": 27, "minus": 27, "8": 28, "0": 29,
    "]": 30, "bracketright": 30, "o": 31, "u": 32, "[": 33, "bracketleft": 33, "i": 34, "p": 35, "l": 37, "j": 38, "'": 39, "apostrophe": 39, "k": 40,
    ";": 41, "semicolon": 41, "\\": 42, "backslash": 42, ",": 43, "comma": 43, "/": 44, "slash": 44, "n": 45, "m": 46, ".": 47, "period": 47, "`": 50, "grave": 50,
    "return": 36, "enter": 36, "kp_enter": 76, "tab": 48, "space": 49, "backspace": 51, "delete": 117, "forwarddelete": 117, "escape": 53, "esc": 53,
    "left": 123, "right": 124, "down": 125, "up": 126, "home": 115, "end": 119,
    "page_up": 116, "pageup": 116, "prior": 116, "page_down": 121, "pagedown": 121, "next": 121,
    "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98, "f8": 100, "f9": 101, "f10": 109, "f11": 103, "f12": 111,
]

func press(_ combo: String, holdMilliseconds: UInt32 = 12) {
    var parts = combo == "+" ? ["="] : combo.split(separator: "+").map(String.init)
    guard let last = parts.popLast() else { fail("empty key") }
    var modifiers = flags(parts.joined(separator: "+"))
    if combo == "+" { modifiers.insert(.maskShift) }
    guard let code = keyCodes[last.lowercased()] else { fail("unknown key: \(last)") }
    if last.count == 1, last != last.lowercased() { modifiers.insert(.maskShift) }
    guard let down = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: true),
          let up = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: false) else { fail("cannot create a key event") }
    down.flags = modifiers
    up.flags = modifiers
    down.post(tap: .cghidEventTap)
    pause(holdMilliseconds)
    up.post(tap: .cghidEventTap)
    pause(12)
}

/// Types any Unicode text, independent of the active keyboard layout. Tajik letters included.
func typeText(_ string: String) {
    let lines = string.replacingOccurrences(of: "\r\n", with: "\n").components(separatedBy: "\n")
    for (index, line) in lines.enumerated() {
        if index > 0 { press("return") }
        for character in line {
            let units = Array(String(character).utf16)
            guard let down = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: true),
                  let up = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: false) else { fail("cannot create a key event") }
            down.flags = []
            up.flags = []
            down.keyboardSetUnicodeString(stringLength: units.count, unicodeString: units)
            up.keyboardSetUnicodeString(stringLength: units.count, unicodeString: units)
            down.post(tap: .cghidEventTap)
            up.post(tap: .cghidEventTap)
            pause(6)
        }
    }
}

func cursor() -> CGPoint { return CGEvent(source: nil)?.location ?? .zero }

func mouse(_ type: CGEventType, _ point: CGPoint, _ button: CGMouseButton, clicks: Int64 = 1, _ modifiers: CGEventFlags = []) {
    guard let event = CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: point, mouseButton: button) else { fail("cannot create a mouse event") }
    event.setIntegerValueField(.mouseEventClickState, value: clicks)
    event.flags = modifiers
    event.post(tap: .cghidEventTap)
}

func click(_ point: CGPoint, _ name: String, _ count: Int, _ modifiers: CGEventFlags) {
    let (button, down, up): (CGMouseButton, CGEventType, CGEventType)
    switch name {
    case "right": (button, down, up) = (.right, .rightMouseDown, .rightMouseUp)
    case "middle": (button, down, up) = (.center, .otherMouseDown, .otherMouseUp)
    default: (button, down, up) = (.left, .leftMouseDown, .leftMouseUp)
    }
    mouse(.mouseMoved, point, .left)
    pause(40)
    for n in 1...max(1, count) {
        mouse(down, point, button, clicks: Int64(n), modifiers)
        pause(25)
        mouse(up, point, button, clicks: Int64(n), modifiers)
        pause(40)
    }
}

func frontWindow() -> [String: Any] {
    let app: (pid: Int32, bundle: String, name: String) = MainActor.assumeIsolated {
        let front = NSWorkspace.shared.frontmostApplication
        return (front?.processIdentifier ?? -1, front?.bundleIdentifier ?? "", front?.localizedName ?? "")
    }
    var title = ""
    let options: CGWindowListOption = [.optionOnScreenOnly, .excludeDesktopElements]
    if let windows = CGWindowListCopyWindowInfo(options, kCGNullWindowID) as? [[String: Any]] {
        for window in windows {
            let owner = (window[kCGWindowOwnerPID as String] as? NSNumber)?.int32Value
            let layer = (window[kCGWindowLayer as String] as? NSNumber)?.intValue
            if owner == app.pid, layer == 0 {
                title = window[kCGWindowName as String] as? String ?? ""
                break
            }
        }
    }
    return ["bundle": app.bundle, "app": app.name, "title": title]
}

switch command {
case "info":
    let bounds = CGDisplayBounds(CGMainDisplayID()) // in points, the unit mouse events use
    guard bounds.width > 0 else { fail("no display") }
    printJSON([
        "width": Int(bounds.width), "height": Int(bounds.height),
        "screenRecording": CGPreflightScreenCaptureAccess(), "accessibility": AXIsProcessTrusted(),
    ])
case "request":
    // Shows the system prompts that lead to the right page of System Settings.
    if !CGPreflightScreenCaptureAccess() { _ = CGRequestScreenCaptureAccess() }
    _ = AXIsProcessTrustedWithOptions(["AXTrustedCheckOptionPrompt": true] as CFDictionary)
    print("ok")
case "front":
    printJSON(frontWindow())
case "cursor":
    let p = cursor()
    printJSON(["x": Int(p.x), "y": Int(p.y)])
case "move":
    mouse(.mouseMoved, CGPoint(x: number(1), y: number(2)), .left)
case "click": // x y button count modifiers
    click(CGPoint(x: number(1), y: number(2)), text(3), Int(number(4)), flags(args.count > 5 ? args[5] : ""))
case "down":
    mouse(.leftMouseDown, cursor(), .left)
case "up":
    mouse(.leftMouseUp, cursor(), .left)
case "drag": // x0 y0 x1 y1 modifiers
    let from = CGPoint(x: number(1), y: number(2)), to = CGPoint(x: number(3), y: number(4))
    let modifiers = flags(args.count > 5 ? args[5] : "")
    mouse(.mouseMoved, from, .left)
    pause(60)
    mouse(.leftMouseDown, from, .left, clicks: 1, modifiers)
    for step in 1...20 {
        let k = CGFloat(step) / 20
        mouse(.leftMouseDragged, CGPoint(x: from.x + (to.x - from.x) * k, y: from.y + (to.y - from.y) * k), .left, clicks: 1, modifiers)
        pause(12)
    }
    mouse(.leftMouseUp, to, .left, clicks: 1, modifiers)
case "scroll": // x y dx dy modifiers; positive dy scrolls the page down
    mouse(.mouseMoved, CGPoint(x: number(1), y: number(2)), .left)
    pause(30)
    let modifiers = flags(args.count > 5 ? args[5] : "")
    let dx = Int32(number(3)), dy = Int32(number(4))
    let steps = max(abs(dx), abs(dy))
    if steps > 0 {
        for _ in 0..<steps {
            guard let event = CGEvent(scrollWheelEvent2Source: nil, units: .line, wheelCount: 2, wheel1: -dy.signum() * 3, wheel2: -dx.signum() * 3, wheel3: 0) else { fail("cannot create a scroll event") }
            event.flags = modifiers
            event.post(tap: .cghidEventTap)
            pause(20)
        }
    }
case "type":
    typeText(text(1))
case "key": // combo repeat
    for _ in 0..<max(1, Int(number(2))) { press(text(1)) }
case "hold": // combo milliseconds
    press(text(1), holdMilliseconds: UInt32(max(1, number(2))))
case "quit":
    let name = text(1).lowercased()
    let count: Int = MainActor.assumeIsolated {
        let running = NSWorkspace.shared.runningApplications.filter { $0.activationPolicy == .regular && ($0.localizedName?.lowercased() == name || $0.bundleIdentifier?.lowercased() == name) }
        for app in running { _ = app.terminate() } // polite: the app may still ask to save
        return running.count
    }
    if count == 0 { fail("\(text(1)) is not running") }
    print("ok")
default:
    fail("unknown command: \(command)")
}
