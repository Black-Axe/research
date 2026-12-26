import SwiftUI
struct PlantListView: View {
    let store: PlantStore
    @State private var adding = false
    @State private var error = ""

    var body: some View {
        NavigationStack {
            List {


                ForEach(store.plants) { p in
                    NavigationLink { PlantDetailView(store: store, id: p.id) } label: {
                        VStack(alignment: .leading) { Text(p.name); Text(p.dueDate(calendar: .current), style: .date); Text(p.dueState(on: Date(), calendar: .current).rawValue) }
                    }.swipeActions { Button("Delete", role: .destructive) { do { _ = try store.delete(id: p.id) } catch { self.error = String(describing: error) } } }
                }
                if !error.isEmpty { Text(error).foregroundStyle(.red) }
            }.navigationTitle("Waterlog")
            .toolbar {
                Button("Add") { adding = true }




            }
            .sheet(isPresented: $adding) { PlantEditorView(store: store) }

        }
    }

}
