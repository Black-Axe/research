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
var c = Calendar(identifier:.gregorian); c.timeZone = TimeZone(identifier:"America/New_York")!
let last = date(2024,3,8,12,0,c), end = date(2024,3,11,23,0,c)
let p = Plant(id:a,name:"Fern",intervalDays:1,lastWatered:last,pausedUntil:end)
expect(p.dueDate(calendar:c) == date(2024,3,11,0,0,c),"pause midnight")
expect(p.dueState(on:date(2024,3,10,12,0,c),calendar:c) == .paused,"paused status")
expect(p.dueState(on:date(2024,3,11,1,0,c),calendar:c) == .today,"resume day")
expect(p.daysUntilDue(on:date(2024,3,10,12,0,c),calendar:c) == 1,"pause DST distance")
let s = try PlantStore(plants:[p,plant(b,"Cactus",30,last)])
expect(s.visiblePlants(query:"",filter:.paused,sort:.dueDate,on:date(2024,3,10,12,0,c),calendar:c).map(\.id) == [a],"pause filter")
expect(s.visiblePlants(query:"",filter:.upcoming,sort:.name,on:date(2024,3,10,12,0,c),calendar:c).map(\.id) == [b],"paused excluded")
try s.setPause(id:a,until:nil)
expect(s.plant(id:a)?.dueState(on:date(2024,3,10,12,0,c),calendar:c) == .overdue,"resume")
try s.undo(); expect(s.plant(id:a)?.pausedUntil == end,"undo pause")
_ = try s.water(id:a,at:date(2024,3,10,12,0,c))
expect(s.plant(id:a)?.pausedUntil == end,"water retains pause")
fails(.invalidDate,"invalid pause") { try s.setPause(id:a,until:Date(timeIntervalSinceReferenceDate:.infinity)) }
fails(.notFound,"missing pause") { try s.setPause(id:z,until:nil) }
let dir = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent(UUID().uuidString)
try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
defer { try? FileManager.default.removeItem(at:dir) }
let url = dir.appendingPathComponent("pause.json")
try s.save(to:url); let restored = try PlantStore(); try restored.load(from:url)
expect(restored.plants == s.plants && restored.events == s.events,"pause persistence")
let archive = try jsonObject(Data(contentsOf:url))
expect(archive["version"] as? Int == 4,"current archive version")
let later = Plant(id:z,name:"Slow",intervalDays:30,lastWatered:last,pausedUntil:end)
expect(later.dueDate(calendar:c) == c.date(byAdding:.day,value:30,to:c.startOfDay(for:last)),"pause never advances a later due date")
expect(later.dueState(on:date(2024,3,10,12,0,c),calendar:c) == .paused,"pause precedes upcoming")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
