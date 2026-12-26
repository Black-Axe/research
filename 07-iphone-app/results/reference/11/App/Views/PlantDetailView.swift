import SwiftUI
struct PlantDetailView: View {
    let store: PlantStore
    let id: UUID
    @State private var editing = false
    @State private var error = ""
    var body: some View {
        Form {
            if let p = store.plant(id: id) {
                Text(p.name)
                Text(p.dueDate(calendar: .current), style: .date)
                Text(p.dueState(on: Date(), calendar: .current).rawValue)
                Text(p.room); Text(p.notes)
                Button("Edit") { editing = true }
                Button("Water now") { do { _ = try store.water(id: id, at: Date()) } catch { self.error = String(describing: error) } }
                Button("Pause one week") { do { try store.setPause(id: id, until: Calendar.current.date(byAdding: .day, value: 7, to: Date())) } catch { self.error = String(describing: error) } }
                Button("Resume") { do { try store.setPause(id: id, until: nil) } catch { self.error = String(describing: error) } }
                Button("Delete", role: .destructive) { do { _ = try store.delete(id: id) } catch { self.error = String(describing: error) } }
                ForEach(store.history(for: id)) { event in HStack { Text(event.date, style: .date); Button("Remove log") { do { try store.removeEvent(id: event.id) } catch { self.error = String(describing: error) } } } }
            } else { Text("Plant removed") }
            if !error.isEmpty { Text(error).foregroundStyle(.red) }
        }.sheet(isPresented: $editing) { PlantEditorView(store: store, original: store.plant(id: id)) }
    }
}
