import Foundation

struct Plant: Identifiable, Codable, Equatable {
    let id: UUID
    var name: String
    var intervalDays: Int
    var lastWatered: Date

    init(id: UUID = UUID(), name: String, intervalDays: Int, lastWatered: Date) {
        self.id = id; self.name = name; self.intervalDays = intervalDays; self.lastWatered = lastWatered

    }
    func validated() throws -> Plant {
        var p = self
        p.name = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !p.name.isEmpty, p.name.count <= 60 else { throw WaterlogError.invalidName }
        guard (1...365).contains(intervalDays) else { throw WaterlogError.invalidInterval }
        guard lastWatered.timeIntervalSinceReferenceDate.isFinite else { throw WaterlogError.invalidDate }

        return p
    }
    static let samples = [Plant(name: "Fern", intervalDays: 3, lastWatered: Date(timeIntervalSince1970: 1704110400)), Plant(name: "Cactus", intervalDays: 14, lastWatered: Date(timeIntervalSince1970: 1704110400))]

}
