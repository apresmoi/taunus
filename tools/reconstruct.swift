// Turns a folder of photos into a textured 3D model with Apple's photogrammetry engine.
// Usage: reconstruct <photos-folder> <output-folder> <name> [preview|full]
// Writes <name>.usdz, and <name>-cameras.json with the position each photo was taken from.
import Foundation
import RealityKit

setvbuf(stdout, nil, _IONBF, 0)

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

let arguments = CommandLine.arguments
guard arguments.count >= 4 else { fail("Usage: reconstruct <photos-folder> <output-folder> <name> [preview|full]") }
guard PhotogrammetrySession.isSupported else { fail("This Mac can't run Apple's photogrammetry engine.") }

let photos = URL(fileURLWithPath: arguments[1], isDirectory: true)
let output = URL(fileURLWithPath: arguments[2], isDirectory: true)
let name = arguments[3]
let quality = arguments.count > 4 ? arguments[4] : "full"
guard ["preview", "full"].contains(quality) else { fail("Unknown quality \"\(quality)\". Use preview or full.") }

let model = output.appendingPathComponent("\(name).usdz")
let cameras = output.appendingPathComponent("\(name)-cameras.json")
try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)

var configuration = PhotogrammetrySession.Configuration()
configuration.featureSensitivity = .high
// Masking cuts out a single object. An engine bay or a parked car is a whole scene.
configuration.isObjectMaskingEnabled = false
// 250,000 is the most triangles the engine gives a custom build.
configuration.customDetailSpecification.maximumPolygonCount = quality == "preview" ? 25_000 : 250_000
configuration.customDetailSpecification.maximumTextureDimension = quality == "preview" ? .twoK : .eightK
configuration.customDetailSpecification.textureFormat = .jpeg(compressionQuality: 0.9)
configuration.customDetailSpecification.outputTextureMaps = [.diffuseColor, .normal]

let session = try PhotogrammetrySession(input: photos, configuration: configuration)

func saveCameras(_ poses: PhotogrammetrySession.Poses) throws {
    let placed = poses.urlsBySample.sorted { $0.value.lastPathComponent < $1.value.lastPathComponent }
    var rows: [[String: Any]] = []
    for (sample, url) in placed {
        guard let pose = poses.posesBySample[sample] else {
            print("Not placed: \(url.lastPathComponent)")
            continue
        }
        let position = pose.translation, rotation = pose.rotation.vector
        rows.append([
            "file": url.lastPathComponent,
            "position": [position.x, position.y, position.z],
            "quaternion": [rotation.x, rotation.y, rotation.z, rotation.w],
        ])
    }
    print("Placed \(rows.count) of \(placed.count) photos")
    try JSONSerialization.data(withJSONObject: rows, options: [.prettyPrinted, .sortedKeys]).write(to: cameras)
}

Task {
    do {
        var lastPercent = -1
        for try await event in session.outputs {
            switch event {
            case .requestProgress(.modelFile, let fraction):
                let percent = Int(fraction * 100) / 10 * 10
                if percent != lastPercent { lastPercent = percent; print("\(percent)%") }
            case .requestComplete(_, .poses(let poses)):
                try saveCameras(poses)
            case .requestComplete(_, .modelFile(let url)):
                print("Model: \(url.path)")
            case .invalidSample(let id, let reason):
                print("Unusable photo \(id): \(reason)")
            case .requestError(_, let error):
                fail("Build failed: \(error.localizedDescription)")
            case .processingComplete:
                exit(0)
            default:
                break
            }
        }
    } catch {
        fail("Build failed: \(error.localizedDescription)")
    }
}
try session.process(requests: [.modelFile(url: model, detail: .custom), .poses])
RunLoop.main.run()
