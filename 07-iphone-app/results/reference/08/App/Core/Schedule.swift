import Foundation

enum DueState: String, Codable { case upcoming, today, overdue, paused }
extension Plant {
    func dueDate(calendar: Calendar) -> Date {
        calendar.date(byAdding: .day, value: intervalDays, to: calendar.startOfDay(for: lastWatered))!
    }
    func dueState(on now: Date, calendar: Calendar) -> DueState {
        let due = dueDate(calendar: calendar), today = calendar.startOfDay(for: now)
        if due < today { return .overdue }
        return due == today ? .today : .upcoming
    }
    func daysUntilDue(on now: Date, calendar: Calendar) -> Int {
        calendar.dateComponents([.day], from: calendar.startOfDay(for: now), to: dueDate(calendar: calendar)).day!
    }
}
