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
let source = try PlantStore(plants:[plant(a,"Incoming"),plant(z,"New")])
_ = try source.waterMany(ids:[a,z],at:date(2024,1,8))
let bytes = try source.exportData()
let target = try PlantStore(plants:[plant(b,"Unrelated"),plant(a,"Local")])
let localLog = try target.water(id:a,at:date(2024,1,6))
let otherLog = try target.water(id:b,at:date(2024,1,7))
let originalPlants = target.plants, originalEvents = target.events
let keep = try target.importData(bytes,policy:.keepExisting)
expect(keep == ImportReport(added:1,updated:0,skipped:1),"keep counts")
expect(target.plants.map(\.name) == ["Unrelated","Local","New"],"merge order")
expect(target.history(for:a) == [localLog] && target.history(for:z).count == 1,"skip history")
try target.undo()
expect(target.plants == originalPlants && target.events == originalEvents,"import single undo")
let replace = try target.importData(bytes,policy:.replaceExisting)
expect(replace == ImportReport(added:1,updated:1,skipped:0),"replace counts")
expect(target.plants.map(\.id) == [b,a,z] && target.plant(id:a)?.name == "Incoming","replace positions")
expect(target.events == [otherLog] + source.events,"event replacement order")
try target.undo()
// Build a valid incoming archive whose accepted event collides with a retained event.
var obj = try jsonObject(bytes)
var logs = eventObjects(obj)
logs[0]["id"] = otherLog.id.uuidString; obj["events"] = logs
let conflict = try JSONSerialization.data(withJSONObject:obj)
fails(.duplicateID,"merge event collision") { _ = try target.importData(conflict,policy:.replaceExisting) }
expect(target.plants == originalPlants && target.events == originalEvents,"collision rollback")
let blank = try PlantStore()
let none = try blank.importData(Data("[]".utf8),policy:.keepExisting)
expect(none == ImportReport(added:0,updated:0,skipped:0) && !blank.canUndo,"empty merge")
let same = try blank.importData(try blank.exportData(),policy:.replaceExisting)
expect(same.added == 0 && !blank.canUndo,"export no history")
let skipOnly = try PlantStore(plants:[plant()])
_ = try skipOnly.importData(try PlantStore(plants:[plant()]).exportData(),policy:.keepExisting)
expect(!skipOnly.canUndo,"all skipped no history")
var invalid = try jsonObject(bytes)
var invalidLogs = eventObjects(invalid)
invalidLogs[0]["plantID"] = b.uuidString
invalid["events"] = invalidLogs
let skipAll = try PlantStore(plants:source.plants)
fails(.invalidEvent,"validate skipped input") { _ = try skipAll.importData(try JSONSerialization.data(withJSONObject:invalid),policy:.keepExisting) }
expect(!skipAll.canUndo && skipAll.events.isEmpty,"invalid skipped input atomic")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
