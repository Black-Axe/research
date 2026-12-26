import Foundation
import Observation

@Observable final class PlantStore {
    private(set) var plants: [Plant]

    init(plants: [Plant] = []) throws {
        self.plants = try Self.validatePlants(plants)
    }
    private static func validatePlants(_ values: [Plant]) throws -> [Plant] {
        let clean = try values.map { try $0.validated() }
        guard Set(clean.map(\.id)).count == clean.count else { throw WaterlogError.duplicateID }
        return clean
    }
    func plant(id: UUID) -> Plant? { plants.first { $0.id == id } }
    func add(_ plant: Plant) throws {
        let clean = try plant.validated()
        guard self.plant(id: clean.id) == nil else { throw WaterlogError.duplicateID }

        plants.append(clean)
    }
    func update(_ plant: Plant) throws {
        guard let i = plants.firstIndex(where: { $0.id == plant.id }) else { throw WaterlogError.notFound }
        let clean = try plant.validated()

        plants[i] = clean
    }
    @discardableResult func delete(id: UUID) throws -> Plant {
        guard let i = plants.firstIndex(where: { $0.id == id }) else { throw WaterlogError.notFound }

        let removed = plants.remove(at: i)

        return removed
    }
    func save(to url: URL) throws {
        try ArchiveCodec.encode(plants: plants).write(to: url, options: .atomic)
    }
    func load(from url: URL) throws {
        let archive = try ArchiveCodec.decode(Data(contentsOf: url))
        plants = archive.plants


    }

}
