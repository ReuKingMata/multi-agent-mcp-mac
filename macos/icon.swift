// Render an original icon at every macOS scale, without a third-party graphics package.
import AppKit

let root = URL(fileURLWithPath: CommandLine.arguments[1])
for size in [16, 32, 128, 256, 512] {
    for scale in [1, 2] {
        let width = size * scale
        let image = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: width, pixelsHigh: width,
                                     bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                     colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        let context = NSGraphicsContext(bitmapImageRep: image)!
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = context
        let cg = context.cgContext
        let factor = CGFloat(width) / 1024
        cg.scaleBy(x: factor, y: factor)
        func color(_ rgb: Int) -> NSColor {
            NSColor(srgbRed: CGFloat(rgb >> 16) / 255, green: CGFloat(rgb >> 8 & 255) / 255,
                    blue: CGFloat(rgb & 255) / 255, alpha: 1)
        }
        let tile = NSBezierPath(roundedRect: NSRect(x: 92, y: 92, width: 840, height: 840), xRadius: 195, yRadius: 195)
        cg.saveGState()
        cg.setShadow(offset: CGSize(width: 0, height: -12 * factor), blur: 25 * factor,
                     color: NSColor.black.withAlphaComponent(0.32).cgColor)
        color(0x122445).setFill()
        tile.fill()
        cg.restoreGState()
        NSGradient(colors: [color(0x132349), color(0x234DA2), color(0x447DF6)])!.draw(in: tile, angle: 65)
        let center = NSPoint(x: 512, y: 495)
        let dots = [NSPoint(x: 512, y: 746), NSPoint(x: 280, y: 360), NSPoint(x: 744, y: 360)]
        let lines = NSBezierPath()
        for dot in dots { lines.move(to: center); lines.line(to: dot) }
        lines.lineWidth = 52
        NSColor.white.setStroke()
        lines.stroke()
        for (index, dot) in (dots + [center]).enumerated() {
            let radius: CGFloat = index == 3 ? 113 : 96
            let circle = NSBezierPath(ovalIn: NSRect(x: dot.x-radius, y: dot.y-radius, width: radius*2, height: radius*2))
            NSColor.white.setFill()
            circle.fill()
            color([0x41CDE5, 0xA394FE, 0xFF9F55, 0x1C4285][index]).setFill()
            NSBezierPath(ovalIn: circle.bounds.insetBy(dx: 36, dy: 36)).fill()
        }
        NSGraphicsContext.restoreGraphicsState()
        let name = "icon_\(size)x\(size)" + (scale == 2 ? "@2x" : "") + ".png"
        try image.representation(using: .png, properties: [:])!.write(to: root.appendingPathComponent(name))
    }
}
