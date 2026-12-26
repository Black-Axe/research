import Foundation
struct WateringEvent: Identifiable, Codable, Equatable {
    let id: UUID
    let plantID: UUID
    let date: Date
    init(id: UUID = UUID(), plantID: UUID, date: Date) { self.id = id; self.plantID = plantID; self.date = date }
}
