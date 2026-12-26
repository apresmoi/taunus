// Finds the numbers that are printed on the pages of a manual, and where they stand.
//
// Usage: swift tools/numbers.swift manual|owner
//
// Reads the pages in docs/manual or docs/owner with the text recognition of macOS and writes numbers.json
// beside them: for every page the words with a digit in reading order, each as [word, the word after it,
// left, top, right, bottom], with the places as shares of the page. tools/manual.py uses it to mark on the
// scan where a value is printed. Takes a few minutes for the workshop manual.

import Foundation
import Vision

let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
let folder = root.appendingPathComponent("docs/\(CommandLine.arguments.dropFirst().first ?? "manual")")

func numbers(on page: URL) throws -> [[Any]] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ["es-ES"]
    request.usesLanguageCorrection = false // it would "correct" part numbers
    try VNImageRequestHandler(url: page).perform([request])

    var found: [[Any]] = []
    let lines = (request.results ?? []).sorted { $0.boundingBox.midY > $1.boundingBox.midY }
    for line in lines {
        guard let text = line.topCandidates(1).first else { continue }
        let words = text.string.split(separator: " ")
        for (index, word) in words.enumerated() where word.contains(where: \.isNumber) {
            guard let box = try text.boundingBox(for: word.startIndex..<word.endIndex)?.boundingBox else { continue }
            let places = [box.minX, 1 - box.maxY, box.maxX, 1 - box.minY].map { ($0 * 1000).rounded() / 1000 }
            found.append([String(word), index + 1 < words.count ? String(words[index + 1]) : ""] + places)
        }
    }
    return found
}

var pages: [String: [[Any]]] = [:]
for page in try FileManager.default.contentsOfDirectory(at: folder.appendingPathComponent("pages"), includingPropertiesForKeys: nil) {
    guard page.pathExtension == "jpg", let number = Int(page.deletingPathExtension().lastPathComponent.dropFirst()) else { continue }
    try autoreleasepool { pages[String(number)] = try numbers(on: page) }
    if pages.count % 50 == 0 { print("\(pages.count) pages") }
}
try JSONSerialization.data(withJSONObject: pages, options: [.sortedKeys]).write(to: folder.appendingPathComponent("numbers.json"))
print("\(pages.values.map(\.count).reduce(0, +)) numbers on \(pages.count) pages")
