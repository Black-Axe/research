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
let s = try PlantStore(plants: [plant(b, "fern", 3), plant(a, "Férn", 3), plant(z, "Aloe", 1)])
let now = date(2024, 1, 3)
expect(s.visiblePlants(query: "  FERN \n", filter: .all, sort: .name, on: now, calendar: utc()).map(\.id) == [a,b], "fold and tie")
expect(s.visiblePlants(query: "", filter: .due, sort: .dueDate, on: now, calendar: utc()).map(\.id) == [z], "due filter")
expect(s.visiblePlants(query: "", filter: .upcoming, sort: .name, on: now, calendar: utc()).map(\.id) == [a,b], "upcoming")
expect(s.visiblePlants(query: "", filter: .due, sort: .dueDate, on: date(2024,1,4), calendar: utc()).map(\.id) == [z,a,b], "today included")
expect(s.visiblePlants(query: "none", filter: .all, sort: .name, on: now, calendar: utc()).isEmpty, "no matches")
expect(s.plants.map(\.id) == [b,a,z], "nonmutating query")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
