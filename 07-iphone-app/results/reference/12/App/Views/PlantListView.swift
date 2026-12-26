import SwiftUI
struct PlantListView: View {
    let store: PlantStore
    @State private var adding = false
    @State private var error = ""
    @State private var query = ""
    @State private var filter: PlantFilter = .all
    @State private var sort: PlantSort = .name
    @State private var roomFilter = ""
    @State private var transferring = false
    var body: some View {
        NavigationStack {
            List {
                TextField("Search", text: $query)
                Picker("Show", selection: $filter) { Text("All").tag(PlantFilter.all); Text("Due").tag(PlantFilter.due); Text("Upcoming").tag(PlantFilter.upcoming); Text("Paused").tag(PlantFilter.paused) }
                Picker("Sort", selection: $sort) { Text("Name").tag(PlantSort.name); Text("Due").tag(PlantSort.dueDate) }
                TextField("Room filter", text: $roomFilter)


                ForEach(store.visiblePlants(query: query, filter: filter, sort: sort, on: Date(), calendar: .current, room: roomFilter.isEmpty ? nil : roomFilter)) { p in
                    NavigationLink { PlantDetailView(store: store, id: p.id) } label: {
                        VStack(alignment: .leading) { Text(p.name); Text(p.dueDate(calendar: .current), style: .date); Text(p.dueState(on: Date(), calendar: .current).rawValue) }
                    }.swipeActions { Button("Delete", role: .destructive) { do { _ = try store.delete(id: p.id) } catch { self.error = String(describing: error) } } }
                }
                if !error.isEmpty { Text(error).foregroundStyle(.red) }
            }.navigationTitle("Waterlog")
            .toolbar {
                Button("Add") { adding = true }
                Button("Save") { do { try store.save(to: archiveURL) } catch { self.error = String(describing: error) } }
                Button("Load") { do { try store.load(from: archiveURL) } catch { self.error = String(describing: error) } }
                Button("Undo") { do { try store.undo() } catch { self.error = String(describing: error) } }.disabled(!store.canUndo)
                Button("Water due and save") { do { try store.commit(to: archiveURL) { s in _ = try s.waterMany(ids: s.visiblePlants(query: "", filter: .due, sort: .name, on: Date(), calendar: .current).map(\.id), at: Date()) } } catch { self.error = String(describing: error) } }
                Button("Water due") { do { _ = try store.waterMany(ids: store.visiblePlants(query: "", filter: .due, sort: .name, on: Date(), calendar: .current).map(\.id), at: Date()) } catch { self.error = String(describing: error) } }
                Button("Transfer") { transferring = true }
            }
            .sheet(isPresented: $adding) { PlantEditorView(store: store) }
            .sheet(isPresented: $transferring) { TransferView(store: store) }
        }
    }
    private var archiveURL: URL { FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0].appendingPathComponent("waterlog.json") }
}
