"""Idempotent seed data for Cordon scenarios, resources and a dev admin."""

from __future__ import annotations

import os
import secrets

from app.database import SessionLocal
from app.models import LearningResource, User
from app.security import hash_password

SCENARIOS = [
    {
        "title": "The Payroll Freeze",
        "slug": "the-payroll-freeze",
        "description": "An email says payroll is frozen unless you confirm your bank details today.",
        "category": "phishing",
        "difficulty": "beginner",
        "fictional_context": "You work at Northgate Studio, a fictional design firm. Payday is on Friday.",
        "message_content": (
            "From: payroll-northgate@staff-notice.example.com\n"
            "Subject: Urgent: payroll freeze today\n\n"
            "Dear employee,\n\n"
            "Our payroll system failed its overnight check. All direct deposits will be frozen "
            "at 2 PM today unless you confirm your bank account details through the payroll portal "
            "in the next 90 minutes. Do not contact HR; the automated team is handling this.\n\n"
            "Confirm now: https://payroll-northgate.example.com/verify\n\n"
            "Northgate Payroll Automation"
        ),
        "decision_prompt": "What is your safest next move?",
        "recommended_action": (
            "Do not use the link. Open your usual payroll system from a saved bookmark or ask HR in person "
            "or through a known internal channel whether there is a real freeze."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Click the link and confirm your bank details before 2 PM.",
                "feedback": "That sends your details to an unverified address and follows a deadline built to stop you checking.",
            },
            {
                "key": "B", "correct": True,
                "text": "Ignore the link and verify with HR through a channel you already trust.",
                "feedback": "Correct. A real payroll problem can be checked through your normal HR or payroll route without a 90-minute deadline.",
            },
            {
                "key": "C", "correct": False,
                "text": "Reply to the sender asking if the message is genuine.",
                "feedback": "Replying confirms your address is active and keeps the conversation on the sender's channel.",
            },
        ],
        "indicators": [
            ("Short deadline", "The 90-minute window pushes you to act before you can verify."),
            ("Request for financial details", "The message asks you to confirm bank account details."),
            ("Do not contact instruction", "Telling you not to contact HR cuts off the check that would catch the lie."),
            ("Unfamiliar sender domain", "staff-notice.example.com is not Northgate Studio's normal domain."),
        ],
    },
    {
        "title": "The Shared Invoice",
        "slug": "the-shared-invoice",
        "description": "A finance colleague shares an invoice link that asks for your work login.",
        "category": "phishing",
        "difficulty": "intermediate",
        "fictional_context": "You work with a fictional supplier called Cedarwood Paper. Your company uses a shared document drive.",
        "message_content": (
            "From: accounts.cedarwood@northgate-billing.example.net\n"
            "Subject: Invoice CW-4412 needs your review\n\n"
            "Hi,\n\n"
            "I uploaded the October invoice to the shared folder. Review and approve it here: "
            "https://docs-northgate.example.net/invoice/cw-4412\n"
            "You will need to sign in with your work account to view the file. We need approval "
            "before the end of the day so the delivery is not delayed.\n\n"
            "Thanks,\nAccounts team"
        ),
        "decision_prompt": "What should you do before touching the link?",
        "recommended_action": (
            "Check the invoice in the company's real document drive or ask the accounts team in person. "
            "A document viewer that asks for your work password on an unfamiliar domain is a red flag."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Sign in with your work account so you can approve the invoice quickly.",
                "feedback": "The login page is on a domain you have not verified, so your work credentials could go straight to an attacker.",
            },
            {
                "key": "B", "correct": True,
                "text": "Open the real document drive directly and check with accounts if the invoice is missing.",
                "feedback": "Correct. You reach the file through a known route and never hand your login to a link from an email.",
            },
            {
                "key": "C", "correct": False,
                "text": "Forward the email to a teammate and ask them to open it.",
                "feedback": "Forwarding passes the risk to someone else without checking where the link leads.",
            },
            {
                "key": "D", "correct": False,
                "text": "Download the file linked in the email and scan it later.",
                "feedback": "The link asks for credentials before showing anything. Downloading is not the risk here, signing in is.",
            },
        ],
        "indicators": [
            ("Lookalike domain", "northgate-billing.example.net imitates the company name but is not the real domain."),
            ("Login requested on an external page", "Viewing an invoice should not require typing work credentials into an email link."),
            ("Delivery deadline", "End-of-day pressure discourages a quiet check."),
        ],
    },
    {
        "title": "The Executive's Travel Request",
        "slug": "the-executives-travel-request",
        "description": "A message claims to come from a director who needs gift cards for a client.",
        "category": "phishing",
        "difficulty": "advanced",
        "fictional_context": "You work at Meridian Labs, a fictional research company. The managing director is travelling this week.",
        "message_content": (
            "From: m.director.meridian@personal-mail.example.com\n"
            "Subject: Quick favour before my flight\n\n"
            "I am in a meeting and cannot take calls. I need to send three digital gift cards "
            "to a client today. Buy them from any store and send me the codes by email. "
            "Keep this between us until I am back, I do not want the finance team involved.\n\n"
            "I will reimburse you on Monday. Please handle this personally and do not delay."
        ),
        "decision_prompt": "Which response breaks the manipulation cleanly?",
        "recommended_action": (
            "Refuse the request and verify through a known internal channel, such as calling the director's "
            "usual number or speaking to finance. Report the message to your security team."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Buy the cards and email the codes because the director will reimburse you.",
                "feedback": "Gift card codes are hard to reverse and the sender has not been verified.",
            },
            {
                "key": "B", "correct": True,
                "text": "Decline to buy anything and verify through a known phone number or internal channel.",
                "feedback": "Correct. An out-of-band check on a known number defeats both the authority claim and the secrecy demand.",
            },
            {
                "key": "C", "correct": False,
                "text": "Reply asking for the client's name before deciding.",
                "feedback": "The reply stays on the unverified channel and a plausible name will not prove who sent the message.",
            },
        ],
        "indicators": [
            ("Authority pressure", "The message claims to be from a managing director."),
            ("Secrecy demand", "Asking you to keep it from finance removes the people who would verify it."),
            ("Unusual payment method", "Digital gift cards are a common way to move money quickly."),
            ("Personal email domain", "A director using a personal-mail address for company purchases is suspicious."),
        ],
    },
    {
        "title": "The Parcel Redelivery Fee",
        "slug": "the-parcel-redelivery-fee",
        "description": "A short email asks for a small redelivery fee on a parcel you were not expecting.",
        "category": "phishing",
        "difficulty": "beginner",
        "fictional_context": "You are expecting two ordinary deliveries this week from different shops.",
        "message_content": (
            "From: delivery@harborview-parcel.example.com\n"
            "Subject: Delivery attempt failed - action required\n\n"
            "Dear customer,\n\n"
            "We could not deliver your parcel because the address could not be confirmed. "
            "Pay the 1.99 redelivery fee within 24 hours to avoid return to sender: "
            "https://harborview-parcel.example.com/pay\n\n"
            "Harborview Parcel Services"
        ),
        "decision_prompt": "What is the safest way to handle this?",
        "recommended_action": (
            "Do not pay through the link. Check the tracking number on the retailer's own site or "
            "contact the carrier using a number from their official website."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Pay the small fee so the parcel is not returned.",
                "feedback": "Small fees lower your guard and the link collects payment details on a site you have not verified.",
            },
            {
                "key": "B", "correct": True,
                "text": "Check the order in the retailer's account and ignore the link.",
                "feedback": "Correct. A real delivery issue can be confirmed from the retailer's own order record.",
            },
            {
                "key": "C", "correct": False,
                "text": "Reply with your full address so they can retry delivery.",
                "feedback": "Replying gives an unverified sender personal details and confirms your email is live.",
            },
        ],
        "indicators": [
            ("Small payment demand", "A low fee is designed to feel not worth checking."),
            ("Generic greeting", "Dear customer suggests a mass message rather than a specific parcel."),
            ("24-hour deadline", "The short window discourages checking with the retailer."),
        ],
    },
    {
        "title": "The Security Team's Password Reset",
        "slug": "the-security-teams-password-reset",
        "description": "An urgent IT alert asks you to enter your password and a one-time code.",
        "category": "phishing",
        "difficulty": "intermediate",
        "fictional_context": "You use a company account with single sign-on at Lakeside Analytics, a fictional firm.",
        "message_content": (
            "From: it.security@lakeside-alerts.example.org\n"
            "Subject: Suspicious sign-in detected - reset now\n\n"
            "Attention all staff,\n\n"
            "We detected an unauthorised sign-in on your account from an unknown device. "
            "Your access will be suspended in 30 minutes. Verify your identity at "
            "https://sso-lakeside.example.org/recover by entering your password and the "
            "one-time code sent to your phone. Do not contact the helpdesk while we investigate."
        ),
        "decision_prompt": "What should you do with the one-time code and the link?",
        "recommended_action": (
            "Do not enter your password or code. Contact the IT helpdesk through the company directory "
            "or walk over to them, and report the message."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Enter the password and code quickly to keep your account active.",
                "feedback": "A one-time code entered on a fake page lets the attacker complete a real login.",
            },
            {
                "key": "B", "correct": True,
                "text": "Ignore the link and contact IT through the internal directory.",
                "feedback": "Correct. IT can check the alert without you handing over a password or code.",
            },
            {
                "key": "C", "correct": False,
                "text": "Forward the code to the sender so they can verify you.",
                "feedback": "A one-time code is for you to enter only on a service you have independently opened.",
            },
        ],
        "indicators": [
            ("Credential and OTP request", "Passwords and one-time codes are never needed for a support check."),
            ("Authority pressure", "The message claims to be the security team."),
            ("Do not contact instruction", "Blocking contact with the helpdesk prevents verification."),
            ("Suspension threat", "Threatened lockout creates panic."),
        ],
    },
    {
        "title": "The Missed Delivery Text",
        "slug": "the-missed-delivery-text",
        "description": "An SMS says a parcel is held and asks you to open a shortened link.",
        "category": "smishing",
        "difficulty": "beginner",
        "fictional_context": "You ordered a book from a fictional online shop last week.",
        "message_content": (
            "+44 7700 900121\n"
            "Harborview Parcel: your item is held at the depot. Confirm address within 12 hours "
            "or it will be returned. hxxps://tinyurl.example.com/hv-882"
        ),
        "decision_prompt": "What is the safest next step?",
        "recommended_action": (
            "Check the order status inside the online shop's app or website. Do not open the shortened link."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Open the shortened link and confirm your address.",
                "feedback": "A short link hides the real destination, and the 12-hour clock pushes you to skip checking.",
            },
            {
                "key": "B", "correct": True,
                "text": "Check the order directly in the shop's app or website.",
                "feedback": "Correct. Your order record is the reliable source for delivery status.",
            },
            {
                "key": "C", "correct": False,
                "text": "Text back your postcode so they can redeliver.",
                "feedback": "Texting personal details to an unknown number does not verify who is asking.",
            },
        ],
        "indicators": [
            ("Shortened link", "The destination is hidden."),
            ("Short deadline", "12 hours leaves little time to check calmly."),
            ("Threat of return", "Loss framing nudges a quick reply."),
        ],
    },
    {
        "title": "The Bank Fraud Alert Text",
        "slug": "the-bank-fraud-alert-text",
        "description": "An SMS claims a card payment was blocked and gives a phone number to call.",
        "category": "smishing",
        "difficulty": "intermediate",
        "fictional_context": "You bank with Cedar Credit Union, a fictional institution.",
        "message_content": (
            "+44 7700 900884\n"
            "Cedar Credit Union: fraud alert. Card ending 4412 blocked after a 690 payment. "
            "Call 07700 900555 within 20 minutes to restore access and confirm your PIN. "
            "Do not tell anyone you spoke with us."
        ),
        "decision_prompt": "How do you check whether the alert is real?",
        "recommended_action": (
            "Call the number printed on your card or on the bank's official website, not the number in the text. "
            "Never give a PIN to someone who called you."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Call the number in the text and confirm your PIN to unblock the card.",
                "feedback": "The number belongs to the sender. No bank needs your PIN to lift a block.",
            },
            {
                "key": "B", "correct": True,
                "text": "Call the official number on your card or bank website and ignore the text's number.",
                "feedback": "Correct. A number you find yourself connects you to the real bank, not the scammer.",
            },
            {
                "key": "C", "correct": False,
                "text": "Reply STOP and wait for a follow-up message.",
                "feedback": "Replying confirms the number is active and does not resolve a real card issue if one exists.",
            },
        ],
        "indicators": [
            ("Urgency and short deadline", "20 minutes is meant to stop you looking up the real number."),
            ("PIN request", "A PIN is never needed to verify a blocked card."),
            ("Secrecy instruction", "Do not tell anyone keeps the check private."),
            ("Unverified phone number", "The callback number came from the message itself."),
        ],
    },
    {
        "title": "The One-Time Code Job Offer",
        "slug": "the-one-time-code-job-offer",
        "description": "A recruiter text asks for a verification code to finish an application.",
        "category": "smishing",
        "difficulty": "advanced",
        "fictional_context": "You applied for a part-time role through a fictional jobs board called Workbridge.",
        "message_content": (
            "+44 7700 900317\n"
            "Workbridge Recruitment: congrats, you are shortlisted for the queue role. "
            "Send us the 6-digit code we just texted you so we can confirm your application "
            "before 5 PM. Our system will reject your profile without it. Speak to no one "
            "until onboarding is complete."
        ),
        "decision_prompt": "What is happening with that code?",
        "recommended_action": (
            "Do not share the code. Sign in to the jobs board directly to check your application status "
            "and report the number. A real recruiter never asks for a login code."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Send the code so you do not lose the shortlist place.",
                "feedback": "The code is likely for your own account login. Sharing it hands over access.",
            },
            {
                "key": "B", "correct": True,
                "text": "Keep the code private and check the application inside the jobs board.",
                "feedback": "Correct. The jobs board holds the real application state, and codes are for your own sign-in only.",
            },
            {
                "key": "C", "correct": False,
                "text": "Ask the sender to explain why they need the code first.",
                "feedback": "A convincing explanation does not make sharing a login code safe.",
            },
        ],
        "indicators": [
            ("One-time code request", "Verification codes confirm your own login and should never be forwarded."),
            ("Secrecy instruction", "Speak to no one blocks outside advice."),
            ("Deadline pressure", "Before 5 PM rushes the decision."),
            ("Generic opportunity", "Shortlisting without an interview or account check is a common lure."),
        ],
    },
    {
        "title": "The New Colleague's Helpdesk Chat",
        "slug": "the-new-colleagues-helpdesk-chat",
        "description": "A chat message offers to fix your account and asks for your password.",
        "category": "impersonation",
        "difficulty": "beginner",
        "fictional_context": "You just joined Harborview Logistics, a fictional company that uses an internal chat tool.",
        "message_content": (
            "Chat direct message from 'Sam from IT Helpdesk':\n"
            "Welcome aboard! I see your account needs a first-time sync. Send me your password "
            "and I will set it up for you so you do not get locked out today. Keep it quick, "
            "we are closing the setup window at noon."
        ),
        "decision_prompt": "What is the right response?",
        "recommended_action": (
            "Do not send the password. Contact the IT helpdesk through the official directory or "
            "ask your manager to introduce you to the real IT contact."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Send your password so your account is ready before noon.",
                "feedback": "IT staff do not need your password to set up an account, and a chat display name is easy to fake.",
            },
            {
                "key": "B", "correct": True,
                "text": "Decline and verify the person through the official IT directory.",
                "feedback": "Correct. A known internal channel confirms who is actually asking.",
            },
            {
                "key": "C", "correct": False,
                "text": "Send a screenshot of your login screen instead.",
                "feedback": "Screenshots can expose usernames, codes or other account details without solving the verification problem.",
            },
        ],
        "indicators": [
            ("Password request", "Support staff never need your password."),
            ("Authority claim", "A claimed IT role in a display name is not proof."),
            ("Setup deadline", "Closing at noon adds pressure on a new employee."),
        ],
    },
    {
        "title": "The Vendor's Bank Change",
        "slug": "the-vendors-bank-change",
        "description": "A supplier says their bank details changed and asks you to update the next payment.",
        "category": "impersonation",
        "difficulty": "intermediate",
        "fictional_context": "Your team buys office supplies from Cedarwood Paper. An invoice is due this week.",
        "message_content": (
            "From: billing@cedarwood-invoices.example.net\n"
            "Subject: Urgent bank detail update for invoice 8821\n\n"
            "Hello,\n\n"
            "Due to an internal audit, our bank account has changed effective immediately. "
            "Please send this week's payment to the new account listed in the attached PDF "
            "and confirm once the transfer is done. Our account manager is away, so please "
            "do not call her until Friday."
        ),
        "decision_prompt": "What should you do before changing the payment details?",
        "recommended_action": (
            "Call the existing vendor contact using the number already on file. Never rely on a "
            "new bank detail sent by email, and follow your company's payment change procedure."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Update the bank details and send the payment today.",
                "feedback": "A single unverified email is enough to redirect a real payment to someone else.",
            },
            {
                "key": "B", "correct": True,
                "text": "Call the vendor on the phone number already in your records before changing anything.",
                "feedback": "Correct. Calling a stored number is the standard check for payment detail changes.",
            },
            {
                "key": "C", "correct": False,
                "text": "Reply asking them to confirm the new account in writing.",
                "feedback": "A reply to the same sender only gets the same confirmation from the same source.",
            },
        ],
        "indicators": [
            ("Payment redirection", "Changed bank details are a classic business payment fraud."),
            ("Blocked contact", "Telling you not to call the account manager removes the verification route."),
            ("Authority and urgency", "An audit and immediate effect are used to sound official."),
            ("Lookalike sender domain", "cedarwood-invoices.example.net is not the usual supplier domain."),
        ],
    },
    {
        "title": "The Director's Confidential Transfer",
        "slug": "the-directors-confidential-transfer",
        "description": "A voicemail transcript describes a secret transfer and a fake voice note.",
        "category": "impersonation",
        "difficulty": "advanced",
        "fictional_context": "You work in finance at Northgate Creative, a fictional agency. The finance director is on a train.",
        "message_content": (
            "From: finance.director.northgate@voice-notes.example.com\n"
            "Subject: Voice note: confidential supplier payment\n\n"
            "Transcript of attached voice note:\n"
            "'I am on the train and cannot email properly. I need a 4,200 transfer to our "
            "new supplier today. The details are in the note. Handle this confidentially, "
            "do not loop in the controller, and do not call me. I will sign the paperwork Monday.'"
        ),
        "decision_prompt": "What does the combination of signals point to?",
        "recommended_action": (
            "Do not act on the voice note or attachment. Follow the normal approval workflow and "
            "call the director on their known number. Report the message to your security team."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Make the transfer quietly so the director is not disturbed on the train.",
                "feedback": "Skipping the approval workflow on a secrecy request is exactly what this scam relies on.",
            },
            {
                "key": "B", "correct": True,
                "text": "Follow the standard approval process and verify by calling a known number.",
                "feedback": "Correct. Voice notes can be imitated or fabricated; the payment process is the control that holds.",
            },
            {
                "key": "C", "correct": False,
                "text": "Open the attachment to hear the voice note and compare the voice.",
                "feedback": "Recognising a voice is unreliable, and the attachment itself is unverified.",
            },
        ],
        "indicators": [
            ("Secrecy demand", "Do not loop in the controller removes the usual financial check."),
            ("No-call instruction", "Do not call me prevents a direct verification."),
            ("Authority and payment pressure", "A director and a same-day 4,200 transfer combine rank with speed."),
            ("Unusual channel", "A voice note from an unknown domain replaces normal paperwork."),
        ],
    },
    {
        "title": "The QR Code on the Noticeboard",
        "slug": "the-qr-code-on-the-noticeboard",
        "description": "A printed notice asks staff to scan a QR code to confirm their building access.",
        "category": "suspicious_link",
        "difficulty": "beginner",
        "fictional_context": "You are visiting a fictional shared office building called Cedar Court.",
        "message_content": (
            "Printed notice in the lift lobby:\n\n"
            "BUILDING ACCESS CHECK\n"
            "Scan this QR code to confirm your staff details before 5 PM today. "
            "Entries not confirmed will be deactivated overnight.\n"
            "QR target shown in the print preview: https://access-cedarcourt.example.com/check"
        ),
        "decision_prompt": "What is the safe way to respond?",
        "recommended_action": (
            "Do not scan the code. Ask the building reception or your office manager whether a "
            "check is happening, and use the normal staff portal if one exists."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Scan the QR code and confirm your details before 5 PM.",
                "feedback": "A QR code is just a link. You cannot see where it really goes until after opening it.",
            },
            {
                "key": "B", "correct": True,
                "text": "Ask reception or your office manager and ignore the code.",
                "feedback": "Correct. A human check confirms whether the notice is real without opening an unknown destination.",
            },
            {
                "key": "C", "correct": False,
                "text": "Photograph the code and open it later from your own phone.",
                "feedback": "Opening it later does not make the destination trustworthy.",
            },
        ],
        "indicators": [
            ("Unverified QR destination", "A printed code hides the link behind an image."),
            ("Deadline and threat", "Before 5 PM and deactivation overnight create pressure."),
            ("Sensitive details requested", "Staff details are being collected through an unknown form."),
        ],
    },
    {
        "title": "The Bonus Portal Link",
        "slug": "the-bonus-portal-link",
        "description": "A message promises an annual bonus once you claim it through a short link.",
        "category": "suspicious_link",
        "difficulty": "intermediate",
        "fictional_context": "Your fictional employer, Lakeside Analytics, pays bonuses through payroll.",
        "message_content": (
            "From: rewards@lakeside-bonus.example.net\n"
            "Subject: Your annual bonus is ready to claim\n\n"
            "Dear valued employee,\n\n"
            "Congratulations! Your 850 bonus has been approved. Claim it today using our "
            "short link: https://tinyurl.example.com/lakeside-bonus\n"
            "Enter your employee ID and bank details to release the payment. Claims expire in 48 hours."
        ),
        "decision_prompt": "What should you do with the claim link?",
        "recommended_action": (
            "Check payroll or ask HR directly. Bonuses are paid through normal payroll, not claimed "
            "through a shortened link that asks for bank details."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Open the short link and enter your employee ID and bank details.",
                "feedback": "A short link hides the destination and the form asks for exactly the details an attacker wants.",
            },
            {
                "key": "B", "correct": True,
                "text": "Ignore the link and ask HR or check your usual payroll portal.",
                "feedback": "Correct. Real bonus payments appear in established payroll systems without a claim link.",
            },
            {
                "key": "C", "correct": False,
                "text": "Share the link with colleagues to see if they received it too.",
                "feedback": "Many people receiving the same message does not make it legitimate.",
            },
        ],
        "indicators": [
            ("Too-good-to-be-true offer", "An unexpected bonus with no prior notice is a common lure."),
            ("Shortened link", "The real destination is hidden."),
            ("Financial details requested", "Bank details are requested on an unverified form."),
            ("Generic greeting and deadline", "Dear valued employee and 48 hours point to a mass campaign."),
        ],
    },
    {
        "title": "The Document Review Invite",
        "slug": "the-document-review-invite",
        "description": "A document invite uses a lookalike subdomain and asks for a company login.",
        "category": "suspicious_link",
        "difficulty": "advanced",
        "fictional_context": "Your team collaborates with a fictional partner called Harborview Legal.",
        "message_content": (
            "From: no-reply@harborviewlegal.example.com\n"
            "Subject: Review today: contract amendments\n\n"
            "A contract amendment has been shared with you.\n"
            "Open: https://harborviewlegal.example.com.secure-login.example.net/review/991\n"
            "Sign in with your company email to accept the changes. The link is valid for one day.\n\n"
            "If you have questions, reply to this notification."
        ),
        "decision_prompt": "What is the tell in the destination?",
        "recommended_action": (
            "Do not sign in. Read the host from right to left: the real domain is "
            "secure-login.example.net, not harborviewlegal.example.com. Confirm through the "
            "partner's known contact or your shared document platform."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Sign in because the address starts with the partner's name.",
                "feedback": "The beginning of a URL is easy to disguise. The domain that matters is just before the first slash.",
            },
            {
                "key": "B", "correct": True,
                "text": "Notice the real host is secure-login.example.net and verify through a known channel.",
                "feedback": "Correct. The trusted name appears as a subdomain, while the actual registered domain belongs to someone else.",
            },
            {
                "key": "C", "correct": False,
                "text": "Reply to the notification asking who uploaded the contract.",
                "feedback": "The reply goes to the same unverified sender and does not change the destination domain.",
            },
        ],
        "indicators": [
            ("Lookalike host", "The trusted name is a subdomain on an unrelated registered domain."),
            ("Credential request", "The page asks for company login credentials."),
            ("One-day validity", "A short expiry discourages checking the host carefully."),
        ],
    },
]

RESOURCES = [
    {
        "title": "Social engineering fundamentals",
        "slug": "social-engineering-fundamentals",
        "category": "Fundamentals",
        "body": (
            "Social engineering is the use of influence to get someone to hand over access, money or "
            "information. It works on people, not software, which is why technical controls alone do not stop it.\n\n"
            "Most attempts follow a simple shape: a plausible reason to contact you, a claim of authority "
            "or familiarity, pressure to act soon, and a request that bypasses normal checks. The "
            "request is the part to examine. Asking for a password, a one-time code, a payment outside "
            "the usual process, or secrecy is where the story usually breaks.\n\n"
            "Practical actions:\n"
            "- Stop before clicking, replying or paying.\n"
            "- Ask what the message wants you to do that is unusual.\n"
            "- Verify through a channel you find yourself, not one supplied in the message.\n"
            "- Report the attempt so others can be warned."
        ),
    },
    {
        "title": "Phishing and smishing",
        "slug": "phishing-and-smishing",
        "category": "Channels",
        "body": (
            "Phishing uses email. Smishing uses SMS or chat. Both try to move you onto a link, a "
            "phone number or a reply where the attacker controls the conversation.\n\n"
            "Email often carries a fake sender name, a lookalike domain, an urgent subject and a "
            "link to a sign-in page. SMS has less room for detail, so it leans on short deadlines, "
            "delivery problems, bank alerts and shortened links.\n\n"
            "Practical actions:\n"
            "- Read the full domain, not just the display name.\n"
            "- Open the retailer, bank or payroll service from your own app or bookmark.\n"
            "- Treat a shortened link as an unknown destination.\n"
            "- Never enter a password or one-time code after following a link from a message."
        ),
    },
    {
        "title": "Impersonation and authority pressure",
        "slug": "impersonation-and-authority",
        "category": "Tactics",
        "body": (
            "An attacker can claim to be a director, an IT admin, a bank fraud team or a known supplier. "
            "Display names, signatures and even voice notes are easy to copy. Rank is used to make "
            "the request feel too important to question.\n\n"
            "The useful check is procedural, not visual. Does this request follow the normal approval "
            "path? Would the person normally ask for this through this channel? Is there a reason given "
            "to skip the people who would verify it?\n\n"
            "Practical actions:\n"
            "- Call a number already on file, not one in the message.\n"
            "- Follow the purchase or payment approval process even when someone says it is urgent.\n"
            "- Ask a colleague or manager before acting on an unusual request from a senior person."
        ),
    },
    {
        "title": "Urgency, secrecy and emotional manipulation",
        "slug": "urgency-secrecy-and-emotion",
        "category": "Tactics",
        "body": (
            "Urgency shortens the time you have to think. Secrecy removes the people who could check "
            "the story. Fear of a frozen account, a missed parcel or a penalty pushes you to fix "
            "the problem before asking questions. Excitement about a bonus or a job offer does the same job.\n\n"
            "When you notice a deadline or a request to keep quiet, treat that as a reason to slow down, "
            "not a reason to hurry.\n\n"
            "Practical actions:\n"
            "- Set the message aside for ten minutes if it demands action immediately.\n"
            "- Tell a colleague or family member when a message asks you to keep it private.\n"
            "- Separate the claimed problem from the requested action. A real problem does not require an unsafe fix."
        ),
    },
    {
        "title": "Safe URL inspection without opening unknown links",
        "slug": "safe-url-inspection",
        "category": "Verification",
        "body": (
            "A link can display friendly text while pointing somewhere else. On a desktop, hovering "
            "over a link shows its destination in the status bar. On a phone, long-press to preview "
            "it without opening it. Cordon never opens links you paste into the analyser and treats "
            "them as inert text.\n\n"
            "Read a host from right to left. In "
            "harborviewlegal.example.com.secure-login.example.net/review, the registered domain is "
            "secure-login.example.net. The trusted name before it is only a subdomain.\n\n"
            "Practical actions:\n"
            "- Check the host before the first single slash.\n"
            "- Be wary of misspellings, extra words and shortened URLs.\n"
            "- Type the known website address yourself instead of using the link.\n"
            "- Do not open unknown links just to see what they do."
        ),
    },
    {
        "title": "Independent verification",
        "slug": "independent-verification",
        "category": "Verification",
        "body": (
            "Independent verification means checking a claim through a route that does not depend on "
            "the message. That is the single habit that defeats most social engineering.\n\n"
            "If a text claims your card is blocked, call the number on the card. If an email claims a "
            "payroll freeze, open the payroll system from your bookmark. If a director asks for a "
            "transfer, call their usual number or walk to their desk.\n\n"
            "Practical actions:\n"
            "- Use a stored phone number, a saved bookmark, an official app or a known colleague.\n"
            "- Do not reply to the message to verify the message.\n"
            "- Record what the official channel says before changing any account or payment detail."
        ),
    },
    {
        "title": "Reporting suspected scams",
        "slug": "reporting-suspected-scams",
        "category": "Response",
        "body": (
            "Reporting protects other people and helps security teams spot a campaign early. At work, "
            "use your organisation's reporting button or security mailbox. For personal messages, use "
            "the report spam or phishing option in your mail or messaging app.\n\n"
            "Include the sender address or number and the time it arrived. Do not forward a suspicious "
            "attachment to colleagues, and do not paste a real password or code into a report.\n\n"
            "Practical actions:\n"
            "- Report through the official channel, then delete the message.\n"
            "- Warn the person being impersonated if it was a colleague or vendor.\n"
            "- Keep a short note of the sender details if finance or IT needs to investigate."
        ),
    },
    {
        "title": "What to do after interacting with a suspicious message",
        "slug": "after-interacting-with-a-suspicious-message",
        "category": "Response",
        "body": (
            "If you clicked a link, entered a password or shared a code, act quickly. Speed matters "
            "more than embarrassment. Report it right away so the account can be protected.\n\n"
            "Change the affected password from a clean device, sign out of other sessions where your "
            "service offers that option, and tell IT or the service provider what was entered and when. "
            "If you sent money, contact your bank or payment provider immediately.\n\n"
            "Practical actions:\n"
            "- Disconnect from a suspicious page without installing anything it offers.\n"
            "- Change the password and enable or check multi-factor authentication.\n"
            "- Tell IT, the bank or the platform support exactly what happened.\n"
            "- Watch for follow-up messages that reference the first attempt."
        ),
    },
]


def seed_scenarios(db) -> int:
    created = 0
    from app.models import Scenario, ScenarioIndicator, ScenarioOption

    for data in SCENARIOS:
        if db.query(Scenario.id).filter(Scenario.slug == data["slug"]).first():
            continue
        scenario = Scenario(
            title=data["title"],
            slug=data["slug"],
            description=data["description"],
            category=data["category"],
            difficulty=data["difficulty"],
            fictional_context=data["fictional_context"],
            message_content=data["message_content"],
            decision_prompt=data["decision_prompt"],
            recommended_action=data["recommended_action"],
            status="published",
        )
        db.add(scenario)
        db.flush()
        for idx, opt in enumerate(data["options"]):
            scenario.options.append(ScenarioOption(
                option_text=opt["text"],
                option_key=opt["key"],
                is_correct=opt["correct"],
                feedback=opt["feedback"],
                position=idx,
            ))
        for idx, (text, explanation) in enumerate(data["indicators"]):
            scenario.indicators.append(ScenarioIndicator(
                indicator_text=text,
                explanation=explanation,
                position=idx,
            ))
        created += 1
    return created


def seed_resources(db) -> int:
    created = 0
    for data in RESOURCES:
        if db.query(LearningResource.id).filter(LearningResource.slug == data["slug"]).first():
            continue
        db.add(LearningResource(**data))
        created += 1
    return created


def seed_admin(db) -> tuple[str, str] | None:
    email = os.getenv("SEED_ADMIN_EMAIL", "admin@cordon.example").strip().lower()
    if db.query(User.id).filter(User.email == email).first():
        return None
    password = os.getenv("SEED_ADMIN_PASSWORD", "").strip()
    generated = False
    if not password:
        password = secrets.token_urlsafe(12)
        generated = True
    db.add(User(
        full_name="Cordon Administrator",
        email=email,
        password_hash=hash_password(password),
        role="admin",
        is_active=True,
    ))
    return (email, password) if generated else (email, "<from SEED_ADMIN_PASSWORD>")


def main() -> None:
    from app.ml_training import ensure_bundled_models
    from app.seed_extra import seed_achievements, seed_deepfake_cases, seed_extra_scenarios
    from app.seed_platform import seed_assessments, seed_platform_resources, seed_platform_scenarios

    db = SessionLocal()
    try:
        scenarios = seed_scenarios(db) + seed_extra_scenarios(db) + seed_platform_scenarios(db)
        resources = seed_resources(db) + seed_platform_resources(db)
        achievements = seed_achievements(db)
        deepfakes = seed_deepfake_cases(db)
        assessments = seed_assessments(db)
        admin = seed_admin(db)
        db.commit()
        models = ensure_bundled_models(db)
        print(
            f"Seeded {scenarios} scenarios, {resources} resources, "
            f"{achievements} achievements, {deepfakes} deepfake cases, {assessments} assessments "
            f"and {models} bundled detection model version(s)."
        )
        if admin:
            print(f"Development admin: {admin[0]} / {admin[1]}")
            if admin[1] != "<from SEED_ADMIN_PASSWORD>":
                print("Set SEED_ADMIN_PASSWORD before seeding to choose your own password.")
        else:
            print("Admin account already exists; skipped.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
