import XCTest

final class NotesFlowUITests: XCTestCase {
    @MainActor
    func testAddingANoteShowsItInTheList() {
        let app = XCUIApplication()
        app.launch()
        let text = "Note \(UUID().uuidString.prefix(8))"

        let draft = app.textFields["notes.draft"]
        XCTAssertTrue(draft.waitForExistence(timeout: 5))
        draft.tap()
        draft.typeText(text)
        app.buttons["notes.add"].tap()

        XCTAssertTrue(app.staticTexts[text].waitForExistence(timeout: 5))
    }
}
