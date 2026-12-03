import SwiftUI
import WebKit

/// MACODER mobile (BoduareLabs)
@main
struct macoderApp: App {
  var body: some Scene { WindowGroup { WebContent() } }
}
struct WebContent: UIViewRepresentable {
  func makeUIView(context: Context) -> WKWebView {
    let w = WKWebView()
    if let u = Bundle.main.url(forResource: "index", withExtension: "html", subdirectory: "www") { w.loadFileURL(u, allowingReadAccessTo: u.deletingLastPathComponent()) }
    return w
  }
  func updateUIView(_ v: WKWebView, context: Context) {}
}
