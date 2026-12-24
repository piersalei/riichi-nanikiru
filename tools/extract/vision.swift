// Apple Vision text recognition. For each image path given on stdin: one JSON line [path, [[text, confidence, [[x0, y0, x1, y1] per character]], ...]] in 0..1 coordinates.
import Foundation
import Vision
while let path = readLine() {
  autoreleasepool {
    let req = VNRecognizeTextRequest()
    req.recognitionLanguages = ["ja-JP"]
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = true
    try! VNImageRequestHandler(url: URL(fileURLWithPath: path)).perform([req])
    let rows = req.results!.map { o -> [Any] in
      let t = o.topCandidates(1).first!, s = t.string
      let boxes = s.indices.map { i -> [Double] in
        let b = (try? t.boundingBox(for: i..<s.index(after: i)))?.boundingBox ?? o.boundingBox
        return [b.minX, 1 - b.maxY, b.maxX, 1 - b.minY]
      }
      return [s, Double(t.confidence), boxes]
    }
    print(String(data: try! JSONSerialization.data(withJSONObject: [path, rows]), encoding: .utf8)!)
    fflush(stdout)
  }
}
