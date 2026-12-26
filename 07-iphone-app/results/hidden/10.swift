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
let s = try PlantStore(plants:[plant(),plant(b,"Ivy",2,date(2024,1,5))])
let old = s.plants
fails(.invalidDate,"all validate before writes") { _ = try s.waterMany(ids:[a,b],at:date(2024,1,4)) }
expect(s.plants == old && s.events.isEmpty && !s.canUndo,"batch rollback")
fails(.notFound,"ID precedence") { _ = try s.waterMany(ids:[a,z],at:Date(timeIntervalSinceReferenceDate:.infinity)) }
expect(try s.waterMany(ids:[],at:Date(timeIntervalSinceReferenceDate:.infinity)).isEmpty,"empty batch")
expect(!s.canUndo,"empty no history")
let logs = try s.waterMany(ids:[b,a,b,a],at:date(2024,1,6))
expect(logs.map(\.plantID) == [b,a] && logs == s.events && Set(logs.map(\.id)).count == 2,"dedup order")
expect(s.plants.map(\.id) == [a,b] && s.plants.allSatisfy { $0.lastWatered == date(2024,1,6) },"timestamps and order")
try s.undo()
expect(s.plants == old && s.events.isEmpty && !s.canUndo,"single undo")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
