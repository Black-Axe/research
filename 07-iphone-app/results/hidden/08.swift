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
expect(!s.canUndo,"initial undo")
fails(.nothingToUndo,"empty undo") { try s.undo() }
let e = try s.water(id:a,at:date(2024,1,5))
let watered = s.plants
_ = try s.delete(id:a)
try s.undo()
expect(s.plants == watered && s.events == [e],"undo cascade")
try s.undo()
expect(s.plants == [plant(),plant(b)] && s.events.isEmpty && !s.canUndo,"undo water")
fails(.invalidName,"bad mutation") { try s.add(plant(z,"")) }
expect(!s.canUndo,"failed op no history")
try s.update(plant()); expect(s.canUndo,"identical edit recorded"); try s.undo()
let many = try PlantStore(plants:[plant()])
for i in 1...25 { try many.update(plant(a,"Name \(i)")) }
for _ in 0..<20 { try many.undo() }
expect(many.plants.count == 1 && many.plants[0].name == "Name 5" && !many.canUndo,"bounded history")
let dir = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent(UUID().uuidString)
try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
defer { try? FileManager.default.removeItem(at:dir) }
let url = dir.appendingPathComponent("undo.json")
try s.update(plant(a,"Edited")); try s.save(to:url)
expect(s.canUndo,"save preserves undo")
do { try s.load(from:dir.appendingPathComponent("missing")); expect(false,"missing load") } catch {}
expect(s.canUndo,"failed load preserves undo")
try s.load(from:url)
expect(!s.canUndo,"load clears undo")
let log = try s.water(id:a,at:date(2024,1,8))
try s.removeEvent(id:log.id)
try s.undo()
expect(s.events == [log],"undo log removal")
try s.undo()
expect(s.events.isEmpty && !s.canUndo,"consume log undo")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
