import Foundation
func expect(_ value: @autoclosure () throws -> Bool, _ message: String) {
    do { if try !value() { print("FAIL \(message)"); exit(1) } }
    catch { print("FAIL \(message): \(error)"); exit(1) }
}
func fails(_ expected: WaterlogError, _ message: String, _ work: () throws -> Void) {
    do { try work(); print("FAIL \(message): accepted"); exit(1) }
    catch let error as WaterlogError { expect(error == expected, message + ": wrong error") }
    catch { print("FAIL \(message): \(error)"); exit(1) }
}
func jsonObject(_ data: Data) throws -> [String: Any] {
    guard let object = try JSONSerialization.jsonObject(with: data) as? [String: Any] else { print("FAIL archive must be a JSON object"); exit(1) }
    return object
}
func eventObjects(_ object: [String: Any]) -> [[String: Any]] {
    guard let events = object["events"] as? [[String: Any]], !events.isEmpty else { print("FAIL missing event array"); exit(1) }
    return events
}
func utc() -> Calendar {
    var c = Calendar(identifier: .gregorian)
    c.timeZone = TimeZone(secondsFromGMT: 0)!
    return c
}
func date(_ year: Int, _ month: Int, _ day: Int, _ hour: Int = 12, _ minute: Int = 0, _ calendar: Calendar = utc()) -> Date {
    calendar.date(from: DateComponents(year: year, month: month, day: day, hour: hour, minute: minute))!
}
let a = UUID(uuidString: "00000000-0000-0000-0000-000000000001")!
let b = UUID(uuidString: "00000000-0000-0000-0000-000000000002")!
let z = UUID(uuidString: "00000000-0000-0000-0000-000000000099")!
let base = date(2024, 1, 1)
func plant(_ id: UUID = a, _ name: String = "Fern", _ days: Int = 3, _ last: Date = base) -> Plant {
    Plant(id: id, name: name, intervalDays: days, lastWatered: last)
}

do {
let s = try PlantStore(plants: [plant()])
try s.add(plant(b, "  Ivy ", 4))
expect(s.plants.map(\.id) == [a,b] && s.plant(id: b)?.name == "Ivy", "append and normalize")
try s.update(plant(a, "New", 7))
expect(s.plants.map(\.name) == ["New", "Ivy"], "edit in place")
let before = s.plants
fails(.duplicateID, "duplicate") { try s.add(plant()) }
fails(.notFound, "missing edit") { try s.update(plant(z)) }
fails(.invalidName, "invalid edit") { try s.update(plant(a, "")) }
fails(.notFound, "missing delete") { _ = try s.delete(id: z) }
expect(s.plants == before, "failed changes atomic")
let removed = try s.delete(id: a)
expect(removed == before[0] && s.plant(id: a) == nil && s.plants.map(\.id) == [b], "delete")
fails(.duplicateID, "duplicate init") { _ = try PlantStore(plants: [plant(), plant()]) }
fails(.invalidInterval, "invalid init") { _ = try PlantStore(plants: [plant(a, "x", 0)]) }
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
