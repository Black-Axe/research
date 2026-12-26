import Foundation

enum PlantFilter { case all, due, upcoming, paused }
enum PlantSort { case name, dueDate }
extension PlantStore {
    func visiblePlants(query: String, filter: PlantFilter, sort: PlantSort, on now: Date, calendar: Calendar, room: String? = nil) -> [Plant] {
        let needle = query.trimmingCharacters(in: .whitespacesAndNewlines).folding(options: [.caseInsensitive, .diacriticInsensitive], locale: Locale(identifier: "en_US_POSIX"))
        func key(_ p: Plant) -> String { p.name.folding(options: [.caseInsensitive, .diacriticInsensitive], locale: Locale(identifier: "en_US_POSIX")) }
        return plants.filter { p in
            guard needle.isEmpty || key(p).contains(needle) else { return false }
            if let room {
                let r = room.trimmingCharacters(in: .whitespacesAndNewlines).folding(options: [.caseInsensitive, .diacriticInsensitive], locale: Locale(identifier: "en_US_POSIX"))
                guard p.room.folding(options: [.caseInsensitive, .diacriticInsensitive], locale: Locale(identifier: "en_US_POSIX")) == r else { return false }
            }
            let state = p.dueState(on: now, calendar: calendar)
            switch filter {
            case .all: return true
            case .due: return state == .today || state == .overdue
            case .upcoming: return state == .upcoming
            case .paused: return state == .paused
            }
        }.sorted { lhs, rhs in
            if sort == .dueDate, lhs.dueDate(calendar: calendar) != rhs.dueDate(calendar: calendar) {
                return lhs.dueDate(calendar: calendar) < rhs.dueDate(calendar: calendar)
            }
            if key(lhs) != key(rhs) { return key(lhs) < key(rhs) }
            return lhs.id.uuidString < rhs.id.uuidString
        }
    }
}
