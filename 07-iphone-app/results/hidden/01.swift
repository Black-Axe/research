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
let p = try plant(a, " \nFern  ").validated()
expect(p.name == "Fern" && p.id == a && p.intervalDays == 3 && p.lastWatered == base, "normalized copy")
expect(try JSONDecoder().decode(Plant.self, from: JSONEncoder().encode(p)) == p, "round trip")
fails(.invalidName, "empty") { _ = try plant(a, " \n ").validated() }
fails(.invalidName, "long") { _ = try plant(a, String(repeating: "x", count: 61)).validated() }
fails(.invalidInterval, "zero") { _ = try plant(a, "ok", 0).validated() }
fails(.invalidInterval, "too many days") { _ = try plant(a, "ok", 366).validated() }
fails(.invalidDate, "infinite date") { _ = try plant(a, "ok", 3, Date(timeIntervalSinceReferenceDate: .infinity)).validated() }
expect(try plant(a, String(repeating: "🌱", count: 60), 365).validated().name.count == 60, "character boundary")
expect(plant().id == a && plant(b).id == b && plant() != plant(b), "identity equality")
expect(try plant(a,"x",1).validated().intervalDays == 1, "minimum interval")
fails(.invalidName,"name before interval") { _ = try plant(a,"",0).validated() }
fails(.invalidInterval,"negative interval") { _ = try plant(a,"x",-1).validated() }
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
