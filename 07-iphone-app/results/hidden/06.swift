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
let p = try Plant(id: a, name: "Fern", intervalDays: 3, lastWatered: base, room: "  Kitchen ", notes: " \nkeep ").validated()
expect(p.room == "Kitchen" && p.notes == " \nkeep ", "room normalization notes preservation")
fails(.invalidRoom, "room bound") { _ = try Plant(id:a, name:"x", intervalDays:1, lastWatered:base, room:String(repeating:"x",count:41)).validated() }
fails(.invalidNotes, "notes bound") { _ = try Plant(id:a, name:"x", intervalDays:1, lastWatered:base, notes:String(repeating:"x",count:2001)).validated() }
let s = try PlantStore(plants:[p, plant(b, "Kitchen"), Plant(id:z,name:"Ivy",intervalDays:3,lastWatered:base,room:"Kítchen")])
expect(s.visiblePlants(query:"",filter:.all,sort:.name,on:base,calendar:utc(),room:" KITCHEN ").map(\.id) == [a,z], "room matching")
expect(s.visiblePlants(query:"",filter:.all,sort:.name,on:base,calendar:utc(),room:"").map(\.id) == [b], "unassigned")
expect(s.visiblePlants(query:"Kitchen",filter:.all,sort:.name,on:base,calendar:utc(),room:"Kitchen").isEmpty, "name only search")
let dir = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent(UUID().uuidString)
try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
defer { try? FileManager.default.removeItem(at:dir) }
let url = dir.appendingPathComponent("v2.json")
try s.save(to:url)
let restored = try PlantStore(); try restored.load(from:url)
expect(restored.plants == s.plants, "extended round trip")
let old = Data("{\"version\":1,\"plants\":[{\"id\":\"00000000-0000-0000-0000-000000000001\",\"name\":\"Old\",\"intervalDays\":3,\"lastWatered\":0,\"room\":null,\"notes\":null}]}".utf8)
try old.write(to:url); try restored.load(from:url)
expect(restored.plants.count == 1 && restored.plants[0].room == "" && restored.plants[0].notes == "", "null migration")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
