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
let s = try PlantStore(plants:[plant(),plant(b)])
let e1 = try s.water(id:a,at:date(2024,1,4))
let e2 = try s.water(id:a,at:date(2024,1,4))
let e3 = try s.water(id:a,at:date(2024,1,5))
expect(Set([e1.id,e2.id,e3.id]).count == 3, "unique event identities")
expect(s.history(for:a).first == e3 && s.plant(id:a)?.lastWatered == e3.date, "history and timestamp")
expect(s.history(for:z).isEmpty, "missing history")
let before = s.events
fails(.invalidDate,"backdated") { _ = try s.water(id:a,at:base) }
fails(.notFound,"missing water") { _ = try s.water(id:z,at:base) }
expect(s.events == before, "water failure atomic")
try s.removeEvent(id:e3.id)
expect(s.plant(id:a)?.lastWatered == e3.date && s.events.count == 2, "remove log independent")
let tied = s.history(for:a).map(\.id.uuidString)
expect(tied == tied.sorted(), "event tie order")
let dir = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent(UUID().uuidString)
try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
defer { try? FileManager.default.removeItem(at:dir) }
let url = dir.appendingPathComponent("v3.json")
try s.save(to:url); let restored = try PlantStore(); try restored.load(from:url)
expect(restored.events == s.events && restored.plants == s.plants, "history persistence")
var obj = try jsonObject(Data(contentsOf:url))
var log = eventObjects(obj)
log[0]["plantID"] = z.uuidString; obj["events"] = log
try JSONSerialization.data(withJSONObject:obj).write(to:url)
fails(.invalidEvent,"orphan") { try restored.load(from:url) }
expect(restored.events == s.events && restored.plants == s.plants, "bad archive atomic")
obj["events"] = [log[0],log[0]]
try JSONSerialization.data(withJSONObject:obj).write(to:url)
fails(.duplicateID,"duplicate logs") { try restored.load(from:url) }
_ = try s.delete(id:a)
expect(s.events.isEmpty && s.plant(id:b) != nil, "cascade")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
