"""Race a reset against transport and an interrupted recording against late permission."""

from browser import sync_playwright, start, click, wait, status, expect

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page()
    start(page)
    click(page, "Начать эфир")
    wait(page, "window.peak>0.01")

    def late_reset(route):
        response = route.fetch()
        page.keyboard.press("Space")
        page.wait_for_timeout(250)
        route.fulfill(response=response)

    page.route("**/api/reset", late_reset)
    click(page, "Начать заново")
    status(page, "ready")
    assert page.evaluate("audioLog.at(-1)[0]") == "stop", page.evaluate("audioLog")
    page.unroute("**/api/reset")
    if page.request.get(page.url + "api/show").json()["mic"]:
        page.evaluate(
            """() => {window.stopped=false;navigator.mediaDevices.getUserMedia=()=>new Promise(resolve=>{window.allow=()=>resolve({getTracks:()=>[{stop(){window.stopped=true}}]})})}"""
        )
        click(page, "Спросить голосом")
        expect(page.locator(".message")).to_contain_text("Разрешите")
        page.keyboard.press("Escape")
        page.evaluate("window.allow()")
        wait(page, "window.stopped")
        status(page, "ready")
    click(page, "Начать эфир")
    wait(page, 'audioLog.at(-1)[0]==="start"')
    print("OK reset during playback and revoked late microphone permission")
    browser.close()
