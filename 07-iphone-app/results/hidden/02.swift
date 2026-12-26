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
var c = Calendar(identifier: .gregorian)
c.timeZone = TimeZone(identifier: "America/New_York")!
let p = plant(a, "Fern", 1, date(2024, 3, 9, 22, 0, c))
expect(p.dueDate(calendar: c) == date(2024, 3, 10, 0, 0, c), "spring midnight")
expect(p.dueState(on: date(2024, 3, 10, 23, 0, c), calendar: c) == .today, "same day")
expect(p.daysUntilDue(on: date(2024, 3, 11, 12, 0, c), calendar: c) == -1, "spring day distance")
let f = plant(a, "Fern", 2, date(2024, 11, 2, 23, 0, c))
expect(f.dueDate(calendar: c) == date(2024, 11, 4, 0, 0, c), "fall arithmetic")
expect(f.dueState(on: date(2024, 11, 1, 12, 0, c), calendar: c) == .upcoming, "future")
expect(f.daysUntilDue(on: date(2024, 11, 5, 12, 0, c), calendar: c) == -1, "fall distance")
expect(plant(a, "Fern", 1, date(2024, 2, 28)).dueDate(calendar: utc()) == date(2024, 2, 29, 0), "leap day")
expect(f.dueState(on: date(2024, 11, 6, 12, 0, c), calendar: c) == .overdue, "overdue")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
