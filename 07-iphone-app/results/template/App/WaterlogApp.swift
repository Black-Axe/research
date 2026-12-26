import SwiftUI

@main
struct WaterlogApp: App {
    var body: some Scene { WindowGroup { PlantListView(plants: Plant.samples) } }
}
