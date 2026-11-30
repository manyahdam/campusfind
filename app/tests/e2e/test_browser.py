"""Improvement 10: browser tests of the demo workflow (system level, real forms + CSRF)."""
import re

from playwright.sync_api import expect

from tests.e2e.conftest import PASSWORD, log_in


def report_wallet(page):
    page.get_by_role("link", name="Report found item").click()
    page.get_by_label("Title").fill("Black leather wallet")
    page.get_by_label("Category").select_option(label="Wallet / card")
    page.get_by_label("Where was it found?").fill("Cafeteria")
    page.get_by_label("Public description").fill("Found under a table.")
    page.get_by_label("Private identifying detail").fill("Library card with initials A.Y.")
    page.get_by_role("button", name="Report item").click()


def test_wallet_goes_back_to_its_owner(new_user_page):
    """The live-demo script (US1 + US2), step by step, as three people in three windows."""
    mehmet = new_user_page("mehmet@campus.edu")
    officer = new_user_page("officer@campus.edu")
    ayse = new_user_page("ayse@campus.edu")

    # 1. Mehmet reports a found wallet.
    report_wallet(mehmet)
    expect(mehmet.locator("h1")).to_contain_text("Black leather wallet")

    # 2. Officer confirms it is in the office.
    officer.get_by_role("link", name="Officer desk").click()
    officer.get_by_role("row", name=re.compile("Black leather wallet")) \
        .get_by_role("button", name="Confirm received").click()
    expect(officer.locator(".flash")).to_contain_text("now available")

    # 3. Ayşe finds it and claims it; the private detail is never shown to her (NFR3).
    ayse.get_by_placeholder("Keyword").fill("wallet")
    ayse.get_by_role("button", name="Search").click()
    ayse.get_by_role("link", name=re.compile("Black leather wallet")).click()
    expect(ayse.locator("body")).not_to_contain_text("initials A.Y.")
    ayse.get_by_label("Your description").fill("Brown inside, my library card A.Y. is in it")
    ayse.get_by_role("button", name="Claim this item").click()
    expect(ayse.locator(".flash.success")).to_be_visible()

    # 4. Officer sees the private detail next to the claim, and approves.
    officer.get_by_role("link", name="Officer desk").click()
    officer.get_by_role("link", name=re.compile("Review pending claims")).click()
    expect(officer.locator("body")).to_contain_text("initials A.Y.")
    officer.get_by_role("button", name="Approve").click()

    # 5. Hand-over: without the ID tick the browser refuses to submit (BR7) ...
    officer.get_by_role("link", name="Officer desk").click()
    officer.get_by_role("link", name=re.compile("Hand-over desk")).click()
    officer.get_by_role("button", name="Record hand-over").click()
    assert officer.get_by_role("checkbox").evaluate("box => box.validity.valueMissing")
    expect(officer.locator(".flash")).to_have_count(0)        # nothing was sent to the server
    # ... with it, the item is collected.
    officer.get_by_role("checkbox").check()
    officer.get_by_role("button", name="Record hand-over").click()
    expect(officer.locator(".flash")).to_contain_text(re.compile("collected|handed", re.I))

    # 6. The history on the item page shows every step.
    officer.goto("/items/2")
    history = officer.locator("section", has=officer.get_by_role("heading", name="History"))
    for status in ("Reported", "Available", "Claim pending", "Awaiting pickup", "Collected"):
        expect(history).to_contain_text(status)


def test_member_is_refused_the_officer_desk(new_user_page):
    ayse = new_user_page("ayse@campus.edu")
    expect(ayse.get_by_role("link", name="Officer desk")).to_have_count(0)
    response = ayse.goto("/officer/")
    assert response.status == 403


def test_wrong_password_shows_an_error(browser, server):
    page = browser.new_page(base_url=server)
    log_in(page, "ayse@campus.edu", "not-the-password")
    expect(page.locator(".flash.error")).to_contain_text("Wrong e-mail address or password")
    page.close()


def test_forgotten_password_at_the_office(new_user_page, browser, server):
    """Officer issues a temporary password; the member must replace it at once."""
    officer = new_user_page("officer@campus.edu")
    officer.goto("/officer/users")
    officer.get_by_label("Account e-mail").fill("mehmet@campus.edu")
    officer.get_by_role("button", name="Create temporary password").click()
    temp = officer.locator(".temp-password").inner_text().strip()

    page = browser.new_page(base_url=server)
    log_in(page, "mehmet@campus.edu", temp)
    expect(page.locator("h1")).to_have_text("Change password")
    page.goto("/items")                                       # still forced back
    expect(page.locator("h1")).to_have_text("Change password")
    page.get_by_label("Current password").fill(temp)
    page.get_by_label("New password", exact=False).first.fill("mehmet-new-1")
    page.get_by_label("New password again").fill("mehmet-new-1")
    page.get_by_role("button", name="Change password").click()
    expect(page.locator("h1")).to_have_text("Found items")
    page.close()
    assert temp != PASSWORD
