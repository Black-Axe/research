import SwiftUI
@main
struct WaterlogApp: App {
    @State private var store = try! PlantStore(plants: Plant.samples)
    var body: some Scene { WindowGroup { PlantListView(store: store) } }
}
