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
let dir = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent(UUID().uuidString)
try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
defer { try? FileManager.default.removeItem(at: dir) }
let url = dir.appendingPathComponent("plants.json")
let s = try PlantStore(plants: [plant(), plant(b, "Ivy")])
try s.save(to: url)
let json = try jsonObject(Data(contentsOf: url))
expect((json["version"] as? Int ?? 0) >= 1 && json["plants"] != nil, "versioned envelope")
let loaded = try PlantStore()
try loaded.load(from: url)
expect(loaded.plants == s.plants, "save load")
let legacy = Data("[{\"id\":\"00000000-0000-0000-0000-000000000001\",\"name\":\"  Old \",\"intervalDays\":3,\"lastWatered\":725803200}]".utf8)
try legacy.write(to: url)
try loaded.load(from: url)
expect(loaded.plants.count == 1 && loaded.plants[0].name == "Old" && loaded.plants[0].lastWatered == Date(timeIntervalSinceReferenceDate: 725803200), "literal legacy")
let before = loaded.plants
try Data("{\"version\":999,\"plants\":[]}".utf8).write(to: url)
fails(.unsupportedVersion, "future version") { try loaded.load(from: url) }
try Data("{\"version\":0,\"plants\":[]}".utf8).write(to: url)
fails(.unsupportedVersion, "zero version") { try loaded.load(from: url) }
try Data("broken".utf8).write(to: url)
do { try loaded.load(from: url); expect(false, "corruption accepted") } catch {}
expect(loaded.plants == before, "failed load atomic")
try JSONEncoder().encode([plant(), plant()]).write(to: url)
fails(.duplicateID, "duplicate load") { try loaded.load(from: url) }
do { try loaded.load(from: dir.appendingPathComponent("absent")); expect(false, "missing accepted") } catch {}
do { try loaded.save(to: dir.appendingPathComponent("missing/file")); expect(false, "bad save accepted") } catch {}
expect(loaded.plants == before, "I/O failures atomic")
try Data("{\"version\":1,\"plants\":[],\"futureField\":true}".utf8).write(to: url)
try loaded.load(from: url)
expect(loaded.plants.isEmpty, "empty v1")
} catch { print("FAIL unexpected error: \(error)"); exit(1) }
print("PASS")
