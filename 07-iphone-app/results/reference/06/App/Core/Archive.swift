import Foundation

struct PlantArchive: Codable {
    var version: Int
    var plants: [Plant]

    init(version: Int, plants: [Plant]) { self.version = version; self.plants = plants }

}
enum ArchiveCodec {
    static let currentVersion = 2
    static func encode(plants: [Plant]) throws -> Data {
        try JSONEncoder().encode(PlantArchive(version: currentVersion, plants: plants))
    }
    static func decode(_ data: Data) throws -> PlantArchive {
        let decoder = JSONDecoder()
        var archive: PlantArchive
        if let array = try? decoder.decode([Plant].self, from: data) {
            archive = PlantArchive(version: 1, plants: array)
        } else {
            archive = try decoder.decode(PlantArchive.self, from: data)
        }
        guard (1...currentVersion).contains(archive.version) else { throw WaterlogError.unsupportedVersion }
        archive.plants = try archive.plants.map { try $0.validated() }
        guard Set(archive.plants.map(\.id)).count == archive.plants.count else { throw WaterlogError.duplicateID }

        return archive
    }
}
