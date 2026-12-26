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
enum Probe: Error { case stop }
let dir = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent(UUID().uuidString)
try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
defer { try? FileManager.default.removeItem(at:dir) }
let url = dir.appendingPathComponent("transaction.json")
let s = try PlantStore(plants:[plant()])
try s.update(plant(a,"Prior"))
try s.save(to:url)
let diskBefore = try Data(contentsOf:url), before = s.plants
var calls = 0
try s.commit(to:url) { store in
    calls += 1
    try store.add(plant(b,"Ivy"))
    _ = try store.waterMany(ids:[a,b],at:date(2024,1,9))
    try store.setPause(id:a,until:date(2024,1,12))
}
expect(calls == 1 && s.events.count == 2,"work once")
let loaded = try PlantStore(); try loaded.load(from:url)
expect(loaded.plants == s.plants && loaded.events == s.events,"durable transaction")
let diskAfter = try Data(contentsOf:url)
try s.undo()
expect(s.plants == before && s.events.isEmpty,"single undo transaction")
expect(try Data(contentsOf:url) == diskAfter,"undo memory only")
try s.undo(); expect(s.plants == [plant()] && !s.canUndo,"prior undo retained")
try s.update(plant(a,"Pending"))
let pending = s.plants
let stableDisk = try Data(contentsOf:url)
do {
    try s.commit(to:url) { store in try store.add(plant(b)); _ = try store.water(id:a,at:date(2024,1,8)); throw Probe.stop }
    expect(false,"throwing closure accepted")
} catch Probe.stop {} catch { expect(false,"error identity") }
expect(s.plants == pending && s.events.isEmpty && s.canUndo,"closure rollback")
expect(try Data(contentsOf:url) == stableDisk,"throw preserves destination")
do {
    try s.commit(to:dir.appendingPathComponent("absent/file")) { store in _ = try store.delete(id:a) }
    expect(false,"write failure accepted")
} catch {}
expect(s.plants == pending && s.canUndo,"I/O rollback")
try s.undo(); expect(s.plants == [plant()] && !s.canUndo,"undo history rollback")
try s.commit(to:url) { store in
    expect(!store.canUndo,"no individual undo")
    try store.add(plant(b))
    expect(!store.canUndo,"suppressed undo")
    fails(.nestedCommit,"nested") { try store.commit(to:url) { _ in expect(false,"nested closure called") } }
    fails(.nestedCommit,"save within") { try store.save(to:url) }
    fails(.nestedCommit,"load within") { try store.load(from:url) }
    fails(.nestedCommit,"undo within") { try store.undo() }
    _ = try store.exportData()
}
try s.undo()
expect(s.plants == [plant()] && !s.canUndo,"nested errors caught safely")
try s.commit(to:url) { _ in }
expect(s.canUndo,"empty commit undo")
try s.undo()
try s.add(plant(z))
expect(s.plant(id:z) != nil && diskBefore != diskAfter,"transaction state reset")
let donor = try PlantStore(plants:[plant(b,"Imported")])
_ = try donor.water(id:b,at:date(2024,1,10))
let oldPlants = s.plants, oldEvents = s.events
try s.commit(to:url) { store in
    _ = try store.importData(try donor.exportData(),policy:.replaceExisting)
    _ = try store.delete(id:z)
}
try s.undo()
expect(s.plants == oldPlants && s.events == oldEvents,"import and deletion grouped")
let bounded = try PlantStore(plants:[plant()])
for i in 1...20 { try bounded.update(plant(a,"Edit \(i)")) }
try bounded.commit(to:url) { store in try store.update(plant(a,"Committed")) }
for _ in 0..<20 { try bounded.undo() }
expect(bounded.plants.count == 1 && bounded.plants[0].name == "Edit 1" && !bounded.canUndo,"commit stack capacity")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
