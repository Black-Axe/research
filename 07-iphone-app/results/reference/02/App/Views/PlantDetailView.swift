import SwiftUI
struct PlantDetailView: View {
    let plant: Plant
    var body: some View { Form { Text(plant.name); Text(plant.dueDate(calendar: .current), style: .date); Text(plant.dueState(on: Date(), calendar: .current).rawValue) } }
}
