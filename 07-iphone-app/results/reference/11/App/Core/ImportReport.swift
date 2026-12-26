import Foundation
enum ImportPolicy { case keepExisting, replaceExisting }
struct ImportReport: Equatable {
    let added: Int
    let updated: Int
    let skipped: Int
}
