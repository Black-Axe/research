import Foundation

struct Plant: Identifiable, Codable, Equatable {
    let id: UUID
    var name: String
    var intervalDays: Int
    var lastWatered: Date
    var room: String
    var notes: String
    var pausedUntil: Date?

    init(id: UUID = UUID(), name: String, intervalDays: Int, lastWatered: Date, room: String = "", notes: String = "", pausedUntil: Date? = nil) {
        self.id = id; self.name = name; self.intervalDays = intervalDays; self.lastWatered = lastWatered
        self.room = room; self.notes = notes
        self.pausedUntil = pausedUntil

    }
    func validated() throws -> Plant {
        var p = self
        p.name = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !p.name.isEmpty, p.name.count <= 60 else { throw WaterlogError.invalidName }
        guard (1...365).contains(intervalDays) else { throw WaterlogError.invalidInterval }
        guard lastWatered.timeIntervalSinceReferenceDate.isFinite else { throw WaterlogError.invalidDate }
        p.room = room.trimmingCharacters(in: .whitespacesAndNewlines)
        guard p.room.count <= 40 else { throw WaterlogError.invalidRoom }
        guard notes.count <= 2000 else { throw WaterlogError.invalidNotes }
        if let d = pausedUntil, !d.timeIntervalSinceReferenceDate.isFinite { throw WaterlogError.invalidDate }

        return p
    }
    static let samples = [Plant(name: "Fern", intervalDays: 3, lastWatered: Date(timeIntervalSince1970: 1704110400)), Plant(name: "Cactus", intervalDays: 14, lastWatered: Date(timeIntervalSince1970: 1704110400))]
    enum CodingKeys: String, CodingKey { case id, name, intervalDays, lastWatered, room, notes, pausedUntil }
    init(from decoder: Decoder) throws {
        let box = try decoder.container(keyedBy: CodingKeys.self)
        id = try box.decode(UUID.self, forKey: .id)
        name = try box.decode(String.self, forKey: .name)
        intervalDays = try box.decode(Int.self, forKey: .intervalDays)
        lastWatered = try box.decode(Date.self, forKey: .lastWatered)
        room = try box.decodeIfPresent(String.self, forKey: .room) ?? ""
        notes = try box.decodeIfPresent(String.self, forKey: .notes) ?? ""
        pausedUntil = try box.decodeIfPresent(Date.self, forKey: .pausedUntil)
    }

}
