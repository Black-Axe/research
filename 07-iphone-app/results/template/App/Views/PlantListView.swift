import SwiftUI

struct PlantListView: View {
    @State var plants: [Plant]

    var body: some View {
        NavigationStack {
            List(plants) { plant in
                Text(plant.name)
            }
            .navigationTitle("Waterlog")
        }
    }
}
