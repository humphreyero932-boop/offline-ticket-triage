"""Write the made-up tickets. No real people, schools or tickets are used."""
import csv
import random
from datetime import datetime, timedelta

# (category, fix, four ways that people might describe the same problem)
ISSUES = [
    ("Access", "Unlocked the account and cleared the old password saved on the phone.", [
        "My account is locked again and I can't sign in to anything.",
        "Locked out after the weekend. It says too many attempts but I only tried once.",
        "I changed my password on Friday and now the account keeps locking every hour.",
        "Can someone unlock me please, I am in {room} and cannot log on."]),
    ("Access", "Verified identity and reset the password.", [
        "I forgot my password over the break and need it reset.",
        "Please reset the login for a substitute teacher in {room}.",
        "Password expired this morning and the change screen will not accept a new one.",
        "The self service reset page says my security answers are wrong."]),
    ("Access", "Added the user to the correct security group and asked them to sign in again.", [
        "I moved departments and cannot open the shared drive any more.",
        "Access denied when I open the budget folder, it worked last month.",
        "New staff member needs permission to the {app} folder.",
        "I can see the team folder but it will not let me save files in it."]),
    ("Access", "Registered the new phone for sign in codes and removed the old one.", [
        "I got a new phone and the sign in codes still go to the old one.",
        "The authenticator app is not asking me to approve my login.",
        "Lost my phone, so I can't get the verification code to log on.",
        "It keeps asking for a code from an app I no longer have."]),
    ("Network", "Restarted the access point and moved it to a clearer channel.", [
        "Wi-Fi keeps dropping in {room} every few minutes.",
        "The wireless is very slow at this end of the building.",
        "Laptops lose the wireless signal whenever the whole class gets online.",
        "Only one bar of Wi-Fi in {room}, pages take ages to load."]),
    ("Network", "Replaced the switch and confirmed that all ports were back online.", [
        "Nobody on the second floor has internet.",
        "The whole office is offline, phones and computers.",
        "Every computer in {room} says no network connection.",
        "Internet is down for everyone in the building since 9."]),
    ("Network", "Reinstalled the VPN profile and tested the connection from outside.", [
        "VPN will not connect from home, it stops at verifying.",
        "I can reach the internet at home but the VPN gives an error.",
        "Remote access drops me after ten minutes every time.",
        "Working from home today and the VPN says the server is not responding."]),
    ("Network", "Patched the wall socket to a live switch port and replaced the cable.", [
        "The network socket by my desk in {room} is dead.",
        "Moved to a new desk and the wired connection does not work.",
        "My ethernet cable is plugged in but there is no light on it.",
        "The desk phone has no line since we rearranged {room}."]),
    ("Printing", "Cleared the stuck job and restarted the print spooler.", [
        "My print jobs just sit in the queue and never come out.",
        "Printing says error and I can't delete the document from the queue.",
        "Nothing prints from {room} although the printer looks fine.",
        "One huge document is stuck and it is blocking everyone else's printing."]),
    ("Printing", "Removed the torn paper and cleaned the feed rollers.", [
        "The copier in {room} jams on almost every page.",
        "Paper is stuck inside the printer and I can't reach it.",
        "The printer pulls three sheets at once and then stops.",
        "Another paper jam in the staff room copier."]),
    ("Printing", "Replaced the toner cartridge and ran a cleaning cycle.", [
        "Prints are coming out faded with lines down the page.",
        "The printer in {room} needs toner.",
        "There is a black streak on everything we print.",
        "Colors look wrong on the printouts, the red is missing."]),
    ("Printing", "Installed the printer from the print server and set it as the default.", [
        "The printer in {room} does not show up on my new laptop.",
        "Please add the front office printer to my computer.",
        "It prints to the wrong printer each time, I want the one near me.",
        "My laptop asks for a driver when I try to print."]),
    ("Hardware", "Replaced the battery under warranty.", [
        "Laptop dies as soon as I unplug it.",
        "The battery goes from full to empty in half an hour.",
        "My laptop only works while it is on the charger.",
        "The bottom of my laptop is bulging near the battery."]),
    ("Hardware", "Replaced the projector cable and set the display to duplicate.", [
        "The projector in {room} says no signal.",
        "My screen will not show on the smart board.",
        "Projector turns on but the picture is blue and blank.",
        "The second monitor is not detected since this morning."]),
    ("Hardware", "Replaced the faulty drive and rebuilt the laptop from the standard image.", [
        "The laptop is stuck on a black screen when I start it.",
        "Computer in {room} makes a clicking sound and will not boot.",
        "It says no bootable device found.",
        "My computer restarts by itself again and again and never reaches the desktop."]),
    ("Hardware", "Swapped the keyboard and mouse for a new set.", [
        "Some keys on my keyboard have stopped working.",
        "The mouse pointer jumps around by itself.",
        "Coffee went on the keyboard in {room}, now it types by itself.",
        "The touchpad does not click any more."]),
    ("Software", "Cleared the application cache and installed the latest update.", [
        "{app} crashes when I open a big file.",
        "{app} freezes for a minute each time I save.",
        "{app} closes by itself without any message.",
        "{app} has been stuck on the loading screen since the update."]),
    ("Software", "Approved the request and installed the software from the company portal.", [
        "Please install {app} on my laptop, I need it for next term.",
        "Request for {app} on all the computers in {room}.",
        "It asks for an administrator password when I try to install {app}.",
        "Could I get a license for {app} when you have time?"]),
    ("Software", "Removed unneeded startup programs and finished the pending updates.", [
        "My computer has become really slow this week.",
        "It takes fifteen minutes to start up in the morning.",
        "Windows has said installing updates since yesterday.",
        "Everything on the laptop lags, even typing."]),
    ("Software", "Reset the browser settings and cleared saved site data.", [
        "The attendance website will not load in my browser.",
        "The online gradebook shows a blank page, but it works on a colleague's computer.",
        "The browser keeps opening a strange home page.",
        "Videos do not play in the browser in {room}."]),
    ("Email", "Rebuilt the mail profile and let the mailbox sync again.", [
        "I have not received any email since yesterday.",
        "Outlook says disconnected at the bottom.",
        "My inbox stopped updating on the computer but it is fine on my phone.",
        "Emails sit in the outbox and do not send."]),
    ("Email", "Blocked the sender, removed the message from all mailboxes and reset the password.", [
        "I got a strange email asking me to confirm my password and I clicked the link.",
        "Suspicious message from someone pretending to be the principal.",
        "Several staff got the same fake invoice email.",
        "People say they are getting spam from my address."]),
    ("Email", "Archived old mail and raised the mailbox limit.", [
        "It says my mailbox is full.",
        "I can't send because I am over my storage limit.",
        "Outlook warns that I need to delete messages to free up space.",
        "Attachments bounce back because the mailbox is out of room."]),
    ("Email", "Granted access to the shared mailbox and calendar.", [
        "I need access to the front office shared mailbox.",
        "Can't see my manager's calendar any more.",
        "Please add me to the science staff mailing list.",
        "The shared inbox has disappeared from Outlook."]),
]

ROOMS = ["room 12", "room 104", "room 210", "the library", "the main office", "the computer lab"]
APPS = ["Excel", "Teams", "Adobe Reader", "Zoom", "PowerPoint", "the math app"]
OPENERS = ["", "", "Hi, ", "Hello. ", "Good morning. "]
ENDINGS = ["", "", " Thanks.", " This has happened before.", " I have a class waiting.", " No rush."]
FIELDS = ["id", "opened", "description", "status", "category", "resolution", "wording"]


def build(total=240, still_open=40, seed=7):
    rng = random.Random(seed)
    wordings = [(i, w) for i in range(len(ISSUES)) for w in range(4)]
    # Some problems come up more often than others, as they do in real life.
    weights = [rng.choice([1, 1, 2, 4]) for _ in ISSUES]
    picks = wordings + rng.choices(wordings, [weights[i] for i, _ in wordings], k=total - len(wordings))
    rng.shuffle(picks)
    opened = datetime(2026, 9, 1, 8, 0)
    rows = []
    for number, (i, w) in enumerate(picks, start=1):
        category, fix, texts = ISSUES[i]
        opened += timedelta(hours=rng.randint(2, 20), minutes=rng.randint(0, 59))
        text = texts[w].format(room=rng.choice(ROOMS), app=rng.choice(APPS))
        text = rng.choice(OPENERS) + text[0].upper() + text[1:] + rng.choice(ENDINGS)
        resolved = number <= total - still_open
        rows.append({
            "id": f"T{number:04d}",
            "opened": opened.strftime("%Y-%m-%d %H:%M"),
            "description": text,
            "status": "Resolved" if resolved else "Open",
            "category": category if resolved else "",
            "resolution": fix if resolved else "",
            "wording": f"{i}-{w}",
        })
    return rows


if __name__ == "__main__":
    with open("sample_tickets.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(build())
    print("Wrote sample_tickets.csv")
