import Foundation

enum WaterlogError: Error, Equatable {
    case invalidName, invalidInterval, notFound, duplicateID, invalidDate
    case unsupportedVersion, invalidRoom, invalidNotes, invalidEvent, nothingToUndo, nestedCommit
}
