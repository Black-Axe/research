import Foundation

struct Plant: Identifiable {
    let id = UUID()
    var name: String
    var intervalDays: Int
    var lastWatered: Date

    static let samples = [
        Plant(name: "Fern", intervalDays: 3, lastWatered: Date(timeIntervalSinceNow: -5 * 86400)),
        Plant(name: "Cactus", intervalDays: 14, lastWatered: Date(timeIntervalSinceNow: -2 * 86400)),
    ]
}
