import Foundation
import Observation

@Observable final class PlantStore {
    private(set) var plants: [Plant]
    private(set) var events: [WateringEvent] = []
    private struct Snapshot { var plants: [Plant]; var events: [WateringEvent] }
    private var undoStack: [Snapshot] = []
    var canUndo: Bool { !undoStack.isEmpty }
    private func remember() {
        if isCommitting { return }
        undoStack.append(Snapshot(plants: plants, events: events))
        if undoStack.count > 20 { undoStack.removeFirst() }
    }
    func undo() throws {
        guard !isCommitting else { throw WaterlogError.nestedCommit }
        guard let previous = undoStack.popLast() else { throw WaterlogError.nothingToUndo }
        plants = previous.plants; events = previous.events
    }
    private var isCommitting = false
    func commit(to url: URL, perform work: (PlantStore) throws -> Void) throws {
        guard !isCommitting else { throw WaterlogError.nestedCommit }
        let before = Snapshot(plants: plants, events: events)
        let previousUndo = undoStack
        isCommitting = true
        defer { isCommitting = false }
        do {
            try work(self)
            try ArchiveCodec.encode(plants: plants, events: events).write(to: url, options: .atomic)
            undoStack = previousUndo
            undoStack.append(before)
            if undoStack.count > 20 { undoStack.removeFirst() }
        } catch {
            plants = before.plants; events = before.events; undoStack = previousUndo
            throw error
        }
    }

    init(plants: [Plant] = []) throws {
        self.plants = try Self.validatePlants(plants)
    }
    private static func validatePlants(_ values: [Plant]) throws -> [Plant] {
        let clean = try values.map { try $0.validated() }
        guard Set(clean.map(\.id)).count == clean.count else { throw WaterlogError.duplicateID }
        return clean
    }
    func plant(id: UUID) -> Plant? { plants.first { $0.id == id } }
    func add(_ plant: Plant) throws {
        let clean = try plant.validated()
        guard self.plant(id: clean.id) == nil else { throw WaterlogError.duplicateID }
        remember()
        plants.append(clean)
    }
    func update(_ plant: Plant) throws {
        guard let i = plants.firstIndex(where: { $0.id == plant.id }) else { throw WaterlogError.notFound }
        let clean = try plant.validated()
        remember()
        plants[i] = clean
    }
    @discardableResult func delete(id: UUID) throws -> Plant {
        guard let i = plants.firstIndex(where: { $0.id == id }) else { throw WaterlogError.notFound }
        remember()
        let removed = plants.remove(at: i)
        events.removeAll { $0.plantID == id }
        return removed
    }
    func save(to url: URL) throws {
        guard !isCommitting else { throw WaterlogError.nestedCommit }
        try ArchiveCodec.encode(plants: plants, events: events).write(to: url, options: .atomic)
    }
    func load(from url: URL) throws {
        guard !isCommitting else { throw WaterlogError.nestedCommit }
        let archive = try ArchiveCodec.decode(Data(contentsOf: url))
        plants = archive.plants
        events = archive.events
        undoStack = []
    }
    @discardableResult func water(id: UUID, at date: Date) throws -> WateringEvent {
        guard let i = plants.firstIndex(where: { $0.id == id }) else { throw WaterlogError.notFound }
        guard date.timeIntervalSinceReferenceDate.isFinite, date >= plants[i].lastWatered else { throw WaterlogError.invalidDate }
        let event = WateringEvent(plantID: id, date: date)
        remember()
        events.append(event)
        plants[i].lastWatered = date
        return event
    }
    func history(for id: UUID) -> [WateringEvent] {
        events.filter { $0.plantID == id }.sorted {
            if $0.date != $1.date { return $0.date > $1.date }
            return $0.id.uuidString < $1.id.uuidString
        }
    }
    func removeEvent(id: UUID) throws {
        guard let i = events.firstIndex(where: { $0.id == id }) else { throw WaterlogError.notFound }
        remember()
        events.remove(at: i)
    }
    func setPause(id: UUID, until date: Date?) throws {
        guard let i = plants.firstIndex(where: { $0.id == id }) else { throw WaterlogError.notFound }
        if let date, !date.timeIntervalSinceReferenceDate.isFinite { throw WaterlogError.invalidDate }
        remember()
        plants[i].pausedUntil = date
    }
    @discardableResult func waterMany(ids: [UUID], at date: Date) throws -> [WateringEvent] {
        var seen = Set<UUID>()
        let unique = ids.filter { seen.insert($0).inserted }
        if unique.isEmpty { return [] }
        let indices = try unique.map { id -> Int in
            guard let i = plants.firstIndex(where: { $0.id == id }) else { throw WaterlogError.notFound }
            return i
        }
        guard date.timeIntervalSinceReferenceDate.isFinite, indices.allSatisfy({ date >= plants[$0].lastWatered }) else { throw WaterlogError.invalidDate }
        let added = unique.map { WateringEvent(plantID: $0, date: date) }
        remember()
        for i in indices { plants[i].lastWatered = date }
        events.append(contentsOf: added)
        return added
    }
    func exportData() throws -> Data { try ArchiveCodec.encode(plants: plants, events: events) }
    @discardableResult func importData(_ data: Data, policy: ImportPolicy) throws -> ImportReport {
        let incoming = try ArchiveCodec.decode(data)
        var merged = plants
        var accepted = Set<UUID>()
        var added = 0, updated = 0, skipped = 0
        for p in incoming.plants {
            if let i = merged.firstIndex(where: { $0.id == p.id }) {
                if policy == .keepExisting { skipped += 1; continue }
                merged[i] = p; updated += 1
            } else { merged.append(p); added += 1 }
            accepted.insert(p.id)
        }
        var mergedEvents = events.filter { !accepted.contains($0.plantID) }
        mergedEvents.append(contentsOf: incoming.events.filter { accepted.contains($0.plantID) })
        guard Set(mergedEvents.map(\.id)).count == mergedEvents.count else { throw WaterlogError.duplicateID }
        let report = ImportReport(added: added, updated: updated, skipped: skipped)
        if !accepted.isEmpty {
            remember()
            plants = merged; events = mergedEvents
        }
        return report
    }

}
