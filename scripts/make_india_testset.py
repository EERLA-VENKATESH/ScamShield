"""Generate a synthetic India-style test set. All names, numbers and domains are invented.

Used only as an out-of-distribution check: the SMS model is trained on 2000s UK/Singapore
messages, so this shows how performance shifts on modern Indian bank, UPI and Hinglish text.
"""
import csv
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "india_test_messages.csv"
BANKS = ["SBI", "HDFC", "ICICI", "Axis", "Kotak", "PNB"]
DOMAINS = ["sbi-kyc-verify.xyz", "hdfc-secure-update.top", "axis-refund-claim.click", "kyc-update-now.online"]
SHORT = ["bit.ly/kyc7x", "tinyurl.com/rfnd2", "cutt.ly/upd8"]

SCAM = {
    "KYC": [
        "Dear customer, your {bank} KYC expires today. Update now at {url} or account will be blocked.",
        "{bank} alert: re-KYC pending. Your account will be suspended in 24 hours. Click {url}",
        "Haan ji, aapka {bank} account band ho jayega, abhi {url} par KYC update karein turant.",
        "KYC update mandatory. Share your PAN and Aadhaar details at {url} to avoid freezing.",
    ],
    "Lottery/prize": [
        "Congratulations! You have won Rs {amt} in KBC lucky draw. Share bank details to claim: {url}",
        "Aapne Rs {amt} ka inaam jeeta hai! Claim karne ke liye apni bank details bhejein.",
        "Your mobile number won Rs {amt} in Jio jackpot. Reply with your account number to receive.",
    ],
    "Job": [
        "Work from home job, earn Rs {amt} per day part-time. Register at {url} with Rs 500 fee.",
        "Job offer confirmed. Pay Rs 999 training fee to start. Details: {url}",
    ],
    "Refund/reward": [
        "Your refund of Rs {amt} is pending. Click {url} and enter your UPI PIN to receive it.",
        "Your reward points expire tonight. Redeem cashback now at {url}",
        "Income tax refund of Rs {amt} approved. Submit card CVV at {url} to credit.",
    ],
    "Secret request": [
        "Send your OTP to {phone} to get cashback of Rs {amt}.",
        "Urgent: reply with your UPI PIN to verify your account today.",
        "Bank staff here. Share your CVV and OTP now to unblock your card.",
    ],
    "Urgency": [
        "URGENT: Your SIM will be deactivated tonight. Call {phone} and share Aadhaar details.",
        "Electricity bill not paid, power disconnect at 9:30 pm today. Pay now {url}",
        "{bank} alert: your account will be suspended within 24 hours. Verify at {url}",
    ],
    "Link": [
        "Your parcel delivery failed. Pay Rs 49 customs fee: {url}",
        "Hi {name}, your Amazon order is on hold. Confirm address at {url}",
    ],
}
# Obfuscations applied to some scam messages.
def obfuscate(text, rng):
    choice = rng.random()
    if choice < 0.2:
        return text.replace("KYC", "K.Y.C").replace("OTP", "O T P")
    if choice < 0.35:
        return text.replace("KYC", "ᴋʏᴄ").replace("account", "аccount")  # Cyrillic a
    if choice < 0.5:
        return text.replace("o", "0").replace("i", "1")
    if choice < 0.6:
        return text.replace(" ", "  ")
    return text

GENUINE_BANK = [
    "{bank}: Rs {amt} debited from A/c XX{last4} on {date} at AMAZON. Avl bal Rs {bal}. Not you? Call customer care.",
    "{otp} is your OTP for login to {bank} Net Banking. Valid for 10 mins. Do not share it with anyone.",
    "Dear customer, Rs {amt} credited to your A/c XX{last4} via NEFT. -{bank}",
    "Your {bank} KYC is up to date. No action needed. Thank you.",
    "Your OTP is {otp}. Do not share this with anyone, including bank staff.",
    "{bank}: UPI txn of Rs {amt} to Zomato successful. Ref {rno}.",
    "Your credit card payment of Rs {amt} is due on {date}. Pay through the official app.",
    "{bank} Alert: Your card ending {last4} was used for Rs {amt} at a POS terminal.",
]
GENUINE_OTHER = [
    "Thank you for paying Rs {amt} towards electricity bill. Receipt no {rno}.",
    "Your order #{rno} has been shipped and will arrive by {date}. Track on the app.",
    "Hi {name}, your appointment at {clinic} is confirmed for {date} 10:30 AM.",
    "Your IRCTC ticket PNR {pnr} is confirmed. Happy journey.",
    "Reminder: your electricity bill of Rs {amt} is due on {date}. Pay on the official app.",
    "Your Aadhaar was used for e-KYC verification by your telecom operator. Not you? Call 1947.",
]


def fill(tpl, rng):
    return tpl.format(
        bank=rng.choice(BANKS), url=rng.choice(DOMAINS + SHORT),
        amt=rng.choice([5000, 12500, 25000, 75000, 99000]),
        phone=f"+91{rng.randint(6000000000, 9999999999)}",
        name=rng.choice(["Ravi", "Priya", "Sunita", "Arjun", "Meena"]),
        last4=f"{rng.randint(1000, 9999)}", otp=f"{rng.randint(100000, 999999)}",
        date=rng.choice(["12 Dec", "20 Dec", "3 Jan"]), bal=rng.randint(1000, 90000),
        rno=f"REF{rng.randint(100000, 999999)}", clinic=rng.choice(["City Care Clinic", "Apollo Clinic"]),
        pnr=f"{rng.randint(1000000000, 9999999999)}",
    )


def main(seed=7):
    rng = random.Random(seed)
    rows = []
    for cat, templates in SCAM.items():
        for tpl in templates:
            for _ in range(4):
                rows.append({"text": obfuscate(fill(tpl, rng), rng), "label": 1, "group": cat})
    for tpl in GENUINE_BANK:
        for _ in range(4):
            rows.append({"text": fill(tpl, rng), "label": 0, "group": "genuine_bank_or_otp"})
    for tpl in GENUINE_OTHER:
        for _ in range(3):
            rows.append({"text": fill(tpl, rng), "label": 0, "group": "genuine_other"})
    rng.shuffle(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "group"])
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} synthetic messages to {OUT}")


if __name__ == "__main__":
    main()
