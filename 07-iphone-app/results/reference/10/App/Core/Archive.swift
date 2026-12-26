import Foundation

struct PlantArchive: Codable {
    var version: Int
    var plants: [Plant]
    var events: [WateringEvent]
    init(version: Int, plants: [Plant], events: [WateringEvent]) { self.version = version; self.plants = plants; self.events = events }
    enum CodingKeys: String, CodingKey { case version, plants, events }
    init(from decoder: Decoder) throws {
        let box = try decoder.container(keyedBy: CodingKeys.self)
        version = try box.decode(Int.self, forKey: .version)
        plants = try box.decode([Plant].self, forKey: .plants)
        events = try box.decodeIfPresent([WateringEvent].self, forKey: .events) ?? []
    }
}
enum ArchiveCodec {
    static let currentVersion = 4
    static func encode(plants: [Plant], events: [WateringEvent]) throws -> Data {
        try JSONEncoder().encode(PlantArchive(version: currentVersion, plants: plants, events: events))
    }
    static func decode(_ data: Data) throws -> PlantArchive {
        let decoder = JSONDecoder()
        var archive: PlantArchive
        if let array = try? decoder.decode([Plant].self, from: data) {
            archive = PlantArchive(version: 1, plants: array, events: [])
        } else {
            archive = try decoder.decode(PlantArchive.self, from: data)
        }
        guard (1...currentVersion).contains(archive.version) else { throw WaterlogError.unsupportedVersion }
        archive.plants = try archive.plants.map { try $0.validated() }
        guard Set(archive.plants.map(\.id)).count == archive.plants.count else { throw WaterlogError.duplicateID }
        guard Set(archive.events.map(\.id)).count == archive.events.count else { throw WaterlogError.duplicateID }
        let ids = Set(archive.plants.map(\.id))
        guard archive.events.allSatisfy({ ids.contains($0.plantID) && $0.date.timeIntervalSinceReferenceDate.isFinite }) else { throw WaterlogError.invalidEvent }
        return archive
    }
}
