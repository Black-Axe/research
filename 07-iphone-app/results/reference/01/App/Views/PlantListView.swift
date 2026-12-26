import SwiftUI
struct PlantListView: View {
    @State var plants: [Plant]
    var body: some View {
        NavigationStack { List(plants) { p in VStack(alignment: .leading) { Text(p.name); Text("Every \(p.intervalDays) days") } }.navigationTitle("Waterlog") }
    }
}
