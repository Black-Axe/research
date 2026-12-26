import SwiftUI
struct PlantEditorView: View {
    let store: PlantStore
    let original: Plant?
    @Environment(\.dismiss) private var dismiss
    @State private var name: String
    @State private var interval: Int
    @State private var last: Date
    @State private var room: String
    @State private var notes: String
    @State private var error = ""
    init(store: PlantStore, original: Plant? = nil) {
        self.store = store; self.original = original
        _name = State(initialValue: original?.name ?? "")
        _interval = State(initialValue: original?.intervalDays ?? 3)
        _last = State(initialValue: original?.lastWatered ?? Date())
        _room = State(initialValue: original?.room ?? "")
        _notes = State(initialValue: original?.notes ?? "")
    }
    var body: some View {
        NavigationStack { Form {
            TextField("Name", text: $name)
            Stepper("Interval: \(interval)", value: $interval, in: 1...365)
            DatePicker("Last watered", selection: $last)
            TextField("Room", text: $room)
            TextEditor(text: $notes)
            if !error.isEmpty { Text(error).foregroundStyle(.red) }
            Button("Save") {
                do {
                    let p = Plant(id: original?.id ?? UUID(), name: name, intervalDays: interval, lastWatered: last, room: room, notes: notes, pausedUntil: original?.pausedUntil)
                    if original == nil { try store.add(p) } else { try store.update(p) }
                    dismiss()
                } catch { self.error = String(describing: error) }
            }
        }.navigationTitle(original == nil ? "Add plant" : "Edit plant").toolbar { Button("Cancel") { dismiss() } } }
    }
}
