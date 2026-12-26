import SwiftUI
struct TransferView: View {
    let store: PlantStore
    @State private var text = ""
    @State private var policy: ImportPolicy = .keepExisting
    @State private var result = ""
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        NavigationStack { Form {
            TextEditor(text: $text).frame(minHeight: 180)
            Picker("Conflicts", selection: $policy) { Text("Keep local").tag(ImportPolicy.keepExisting); Text("Replace local").tag(ImportPolicy.replaceExisting) }
            Button("Export") { do { text = String(decoding: try store.exportData(), as: UTF8.self) } catch { result = String(describing: error) } }
            Button("Import") { do { let r = try store.importData(Data(text.utf8), policy: policy); result = "Added: \(r.added), updated: \(r.updated), skipped: \(r.skipped)" } catch { result = String(describing: error) } }
            Text(result)
        }.navigationTitle("Transfer").toolbar { Button("Done") { dismiss() } } }
    }
}
