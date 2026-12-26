import SwiftUI
struct PlantListView: View {
    @State var plants: [Plant]
    var body: some View {
        NavigationStack { List(plants) { p in NavigationLink { PlantDetailView(plant: p) } label: { VStack(alignment: .leading) { Text(p.name); Text(p.dueDate(calendar: .current), style: .date); Text(p.dueState(on: Date(), calendar: .current).rawValue) } } }.navigationTitle("Waterlog") }
    }
}
