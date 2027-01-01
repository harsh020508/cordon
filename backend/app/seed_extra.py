"""Expanded seed content for Cordon v2: 16 new scenarios (total 30 across 6 categories),
10 achievement badges, and 10 multilingual audio deepfake awareness cases.

All names, numbers, organisations and domains are strictly fictional.
"""

from __future__ import annotations

import json

EXTRA_SCENARIOS = [
    # --- Smishing (+2 to reach 5) ---
    {
        "title": "The UPI Refund Reversal",
        "slug": "the-upi-refund-reversal",
        "description": "A text claims an instant refund is pending and asks you to approve a payment collect prompt.",
        "category": "smishing",
        "difficulty": "intermediate",
        "fictional_context": "You bought desk headphones from a fictional electronics store yesterday.",
        "message_content": (
            "SMS from +44 7700 900612\n"
            "RetailPay Support: Your 64.00 refund is queued. Open your payment app and approve "
            "the incoming collect request with your PIN within 15 minutes or the refund expires. "
            "Ref: RF-7721 · Support desk: hxxps://retailpay-refund.example.org/help"
        ),
        "decision_prompt": "What does approving a collect request with your PIN actually do?",
        "recommended_action": (
            "Decline the collect request. You never enter a PIN to receive money or a refund. "
            "Check your order directly inside the store's official app."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Approve the request and enter your PIN so the refund arrives quickly.",
                "feedback": "Approving a collect request with a PIN sends money out of your account instead of receiving a refund.",
            },
            {
                "key": "B", "correct": True,
                "text": "Decline the request and confirm refund status inside the store's real app.",
                "feedback": "Correct. Receiving a refund never requires entering a payment PIN or approving a collect prompt.",
            },
            {
                "key": "C", "correct": False,
                "text": "Open the support link in the SMS to ask for a manual transfer.",
                "feedback": "The link goes to an unverified lookalike domain designed to capture details.",
            },
        ],
        "indicators": [
            ("PIN requested to receive money", "PINs authorise outgoing payments, never incoming refunds."),
            ("15-minute expiry", "Short countdowns discourage checking how payment requests work."),
            ("Lookalike support URL", "retailpay-refund.example.org is not an established merchant domain."),
        ],
    },
    {
        "title": "The SIM Deactivation Warning",
        "slug": "the-sim-deactivation-warning",
        "description": "A telecom SMS warns your SIM will be cut off tonight unless you text back a transfer code.",
        "category": "smishing",
        "difficulty": "advanced",
        "fictional_context": "You use a fictional mobile carrier called Meridian Mobile.",
        "message_content": (
            "SMS from +44 7700 900748\n"
            "Meridian Mobile Alert: Unusual KYC mismatch detected. Your SIM and banking OTPs "
            "will deactivate at 21:00 today. Forward the 6-digit port-out confirmation code we "
            "just sent to keep your number active. Do not contact store support during migration."
        ),
        "decision_prompt": "What attack is this text attempting?",
        "recommended_action": (
            "Never forward a port-out or verification code. Call your mobile carrier using the "
            "official number on its website or inside its verified app."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Forward the 6-digit code right away so your number stays active.",
                "feedback": "Sharing a port-out code lets an attacker hijack your phone number (SIM swap) and intercept banking OTPs.",
            },
            {
                "key": "B", "correct": True,
                "text": "Ignore the request and verify your SIM status through Meridian's official app or stored number.",
                "feedback": "Correct. Blocking store support and requesting a port-out code are classic SIM-swap tactics.",
            },
            {
                "key": "C", "correct": False,
                "text": "Reply with your date of birth to confirm your KYC record.",
                "feedback": "Personal identity fields help attackers impersonate you with the carrier.",
            },
        ],
        "indicators": [
            ("Port-out code request", "A port-out or transfer code lets an attacker move your phone number to their SIM."),
            ("Banking OTP scare", "Mentioning lost OTPs creates urgency around losing financial access."),
            ("Blocked official contact", "Do not contact store support removes your independent check."),
        ],
    },

    # --- Vishing (5 new scripted phone call scenarios) ---
    {
        "title": "The Fake Bank Fraud Desk Call",
        "slug": "the-fake-bank-fraud-desk-call",
        "description": "A caller claims to be from your bank's fraud desk and asks for a one-time code to cancel a payment.",
        "category": "vishing",
        "difficulty": "beginner",
        "fictional_context": "You receive an unexpected phone call at 7 PM. Caller ID displays 'Cedar Credit Fraud'.",
        "message_content": (
            "[CALL TRANSCRIPT · Fictional voice scenario]\n"
            "Caller: Good evening, this is Marcus from Cedar Credit Union Fraud Prevention. "
            "Someone just tried to spend 840 at an electronics store using your card.\n"
            "You: That wasn't me. What do I do?\n"
            "Caller: I can block it right now, but our system just texted a 6-digit cancellation code "
            "to your phone. Read that code back to me immediately so the payment does not clear.\n"
            "Caller: Please stay on the line and do not call the branch while the block runs."
        ),
        "decision_prompt": "What should you do on this call?",
        "recommended_action": (
            "Hang up calmly and call the number printed on the back of your card. "
            "Caller ID can be spoofed, and banks never ask you to read out a one-time code."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Read out the 6-digit code quickly so the 840 payment is stopped.",
                "feedback": "The code actually authorises the attacker's login or transaction rather than cancelling it.",
            },
            {
                "key": "B", "correct": True,
                "text": "Hang up and call the official number printed on your card using a trusted line.",
                "feedback": "Correct. Caller ID is easy to spoof; initiating the call yourself connects you to the real bank.",
            },
            {
                "key": "C", "correct": False,
                "text": "Ask the caller to verify your full card number first.",
                "feedback": "Reading or sharing card details keeps the attacker in control of the conversation.",
            },
        ],
        "indicators": [
            ("Spoofable caller ID", "A displayed bank name does not prove who placed the call."),
            ("One-time code request", "Fraud teams never need you to read back an SMS verification code."),
            ("Keep-on-the-line tactic", "Pressuring you not to hang up blocks independent verification."),
        ],
    },
    {
        "title": "The Remote Technical Support Call",
        "slug": "the-remote-technical-support-call",
        "description": "A caller claims your laptop is sending errors and asks you to install remote-access software.",
        "category": "vishing",
        "difficulty": "beginner",
        "fictional_context": "You work from home on a laptop issued by Northgate Studio, a fictional firm.",
        "message_content": (
            "[CALL TRANSCRIPT · Fictional voice scenario]\n"
            "Caller: Hi, this is Dev from Windows Security Monitoring. Our servers show your "
            "computer is broadcasting critical malware beacons right now.\n"
            "You: Really? My laptop seems fine.\n"
            "Caller: The infection is silent. Open your browser and install QuickAssistRemote "
            "so I can remove it before your files are encrypted. Keep this between us — your "
            "company IT team is offline for maintenance."
        ),
        "decision_prompt": "How do you respond to this unsolicited support call?",
        "recommended_action": (
            "End the call immediately without installing anything. Contact your real IT team "
            "through the company directory or official support ticket portal."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Install the remote tool so the caller can inspect the machine.",
                "feedback": "Remote access software gives a stranger full control over your laptop, files and saved sessions.",
            },
            {
                "key": "B", "correct": True,
                "text": "Hang up without installing anything and check with your company IT helpdesk directly.",
                "feedback": "Correct. Unsolicited security vendors never cold-call individuals asking for remote access.",
            },
            {
                "key": "C", "correct": False,
                "text": "Give them your device serial number so they can send an email report.",
                "feedback": "Stay disengaged; sharing hardware or account identifiers helps follow-up pretext calls.",
            },
        ],
        "indicators": [
            ("Unsolicited malware scare", "Real vendors do not monitor personal laptops by cold phone call."),
            ("Remote-access demand", "Installing third-party control tools hands over full system access."),
            ("Secrecy against internal IT", "Claiming your real IT team is offline removes your trusted safeguard."),
        ],
    },
    {
        "title": "The Fake Tax Compliance Call",
        "slug": "the-fake-tax-compliance-call",
        "description": "A stern caller threatens immediate arrest unless an unpaid tax fine is settled via voucher.",
        "category": "vishing",
        "difficulty": "intermediate",
        "fictional_context": "You receive an automated voicemail asking you to press 1 for the tax compliance unit.",
        "message_content": (
            "[CALL TRANSCRIPT · Fictional voice scenario]\n"
            "Caller: This is Officer Grant with the Revenue Enforcement Unit. There is a filing "
            "discrepancy of 620 against your tax reference. A local warrant will be issued at "
            "4 PM unless you clear the holding bond today.\n"
            "You: Can you send me a formal letter?\n"
            "Caller: There is no time for postal notices. Stay on the call and purchase prepaid "
            "payment vouchers from a nearby shop, then read the serial numbers to close the file."
        ),
        "decision_prompt": "What is the clearest sign this call is fraudulent?",
        "recommended_action": (
            "Hang up. Tax agencies communicate in writing and through official government portals; "
            "they never demand prepaid vouchers or threaten immediate arrest by phone."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Pay half now in vouchers to postpone the warrant.",
                "feedback": "Prepaid vouchers are irreversible and never accepted by real government agencies.",
            },
            {
                "key": "B", "correct": True,
                "text": "Hang up and check your tax status only via the official government portal or mail.",
                "feedback": "Correct. Refusing phone demands and using official records defeats threat-based vishing.",
            },
            {
                "key": "C", "correct": False,
                "text": "Share your national tax ID so they can verify your filing history.",
                "feedback": "Handing over government ID numbers to an unverified caller risks identity theft.",
            },
        ],
        "indicators": [
            ("Arrest threat and 4 PM deadline", "Fear of legal trouble shuts down calm verification."),
            ("Prepaid voucher demand", "No tax or government agency settles balances via retail vouchers."),
            ("Refusal to send written notice", "Real agencies provide verifiable letters and official portal records."),
        ],
    },
    {
        "title": "The IT MFA Fatigue Call",
        "slug": "the-it-mfa-fatigue-call",
        "description": "A caller posing as internal IT pushes MFA notifications repeatedly and asks you to tap Approve.",
        "category": "vishing",
        "difficulty": "intermediate",
        "fictional_context": "Your phone suddenly buzzes with four login approval prompts in a row, followed by a call.",
        "message_content": (
            "[CALL TRANSCRIPT · Fictional voice scenario]\n"
            "Caller: Hey, it's Priya from the Lakeside IT desk. We're running an urgent VPN "
            "patch on your account and those push alerts keep timing out.\n"
            "You: I got four prompts just now.\n"
            "Caller: Yep, that's just our script retrying. Go ahead and tap Approve on the next "
            "one so I can finish the patch and stop the notifications."
        ),
        "decision_prompt": "What should you do when MFA prompts keep popping up during an unexpected call?",
        "recommended_action": (
            "Deny the prompts, hang up, change your password from a known device, and notify your "
            "security team through an official channel. Repeated unexpected prompts mean someone likely has your password."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Tap Approve once so the alerts stop and IT can finish patching.",
                "feedback": "Approving a prompt you did not start lets the attacker complete an active sign-in.",
            },
            {
                "key": "B", "correct": True,
                "text": "Tap Deny, end the call, change your password and report the incident to IT security.",
                "feedback": "Correct. Unexpected MFA prompts indicate credential exposure and need immediate reporting.",
            },
            {
                "key": "C", "correct": False,
                "text": "Leave the alerts unanswered and keep using the same password.",
                "feedback": "Ignoring repeated prompts without reporting or rotating credentials leaves your account exposed.",
            },
        ],
        "indicators": [
            ("MFA push bombing", "Flooding your phone relies on fatigue to trigger an accidental approval."),
            ("Social pretext for approval", "A fake IT caller turns an obvious warning into a routine request."),
            ("Unrequested prompt", "Never approve a login alert that you did not personally initiate."),
        ],
    },
    {
        "title": "The Executive Callback Voicemail",
        "slug": "the-executive-callback-voicemail",
        "description": "A realistic voicemail asks a finance clerk to call a new personal mobile about a vendor hold.",
        "category": "vishing",
        "difficulty": "advanced",
        "fictional_context": "You manage outgoing payments at Harborview Legal, a fictional partnership.",
        "message_content": (
            "[CALL TRANSCRIPT · Fictional voice scenario]\n"
            "Voicemail: 'Hi, it's Elena from Managing Partners. My roaming line is acting up so "
            "I'm calling from a backup SIM on +44 7700 900931. Please release the stalled 9,500 "
            "retainer fee before the court filing window closes at 3 PM. Text me confirmation on "
            "this number only — the partners are in mediation and cannot take office calls.'"
        ),
        "decision_prompt": "Even if the voice sounds familiar, what rule protects the firm?",
        "recommended_action": (
            "Ignore the backup number. Call the partner's stored office line or confirm in person "
            "with a second authorised approver before releasing any transfer."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Release the payment now because the voice sounds just like Elena.",
                "feedback": "Voices can be imitated or synthetically cloned, and sound alone is never a payment control.",
            },
            {
                "key": "B", "correct": True,
                "text": "Follow dual-approval policy and verify through Elena's previously stored number.",
                "feedback": "Correct. Procedural controls defeat voice imitation and urgency combined.",
            },
            {
                "key": "C", "correct": False,
                "text": "Call +44 7700 900931 back and ask for the case reference number.",
                "feedback": "Calling back the number supplied in the voicemail stays inside the attacker's channel.",
            },
        ],
        "indicators": [
            ("Unverified backup number", "Switching to a new phone number cuts off caller verification."),
            ("Familiar voice reliance", "AI voice synthesis makes recognising a voice unreliable."),
            ("Bypassed mediation excuse", "Claiming nobody can take office calls removes dual approval."),
        ],
    },

    # --- Impersonation (+2 to reach 5) ---
    {
        "title": "The Fake HR Policy Sign-Off",
        "slug": "the-fake-hr-policy-sign-off",
        "description": "An email posing as Human Resources asks staff to sign into a policy portal to keep benefits.",
        "category": "impersonation",
        "difficulty": "beginner",
        "fictional_context": "You work at Cedarwood Labs, a fictional biotech company.",
        "message_content": (
            "From: hr.benefits@cedarwood-policies.example.org\n"
            "Subject: Mandatory 2026–27 remote work policy acknowledgement\n\n"
            "Attention all staff,\n"
            "Updated health and remote-work benefits require re-acknowledgement by 6 PM today. "
            "Sign in with your company email and password here to retain coverage: "
            "https://cedarwood-policies.example.org/sign-in\n"
            "Questions? Reply directly to this inbox rather than opening an HR ticket."
        ),
        "decision_prompt": "What is the safest step before signing anything?",
        "recommended_action": (
            "Access HR policies through your company's real intranet bookmark and confirm the "
            "deadline with your HR contact directly."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Sign in through the email link so your benefits stay active.",
                "feedback": "Entering company credentials on an external domain hands account access to attackers.",
            },
            {
                "key": "B", "correct": True,
                "text": "Skip the link, check the real company intranet and confirm with HR directly.",
                "feedback": "Correct. Routine HR updates always appear inside your authenticated company portal.",
            },
            {
                "key": "C", "correct": False,
                "text": "Reply asking HR to attach the policy as a PDF instead.",
                "feedback": "Replying confirms an active inbox and keeps you talking to an unverified sender.",
            },
        ],
        "indicators": [
            ("Impersonated HR domain", "cedarwood-policies.example.org imitates the real organisation name."),
            ("Avoid HR ticket line", "Discouraging official tickets keeps the email away from real HR staff."),
            ("Benefit loss deadline", "6 PM coverage threats rush compliance."),
        ],
    },
    {
        "title": "The Recruiter Equipment Check",
        "slug": "the-recruiter-equipment-check",
        "description": "A fake recruiter offers a remote role and mails a cheque for laptop purchases.",
        "category": "impersonation",
        "difficulty": "intermediate",
        "fictional_context": "You recently posted your CV on a fictional professional network.",
        "message_content": (
            "From: talent.northgate@gmail.com\n"
            "Subject: Immediate remote analyst offer — equipment setup\n\n"
            "Hello,\n"
            "After reviewing your profile, Northgate Studio would like to offer you a remote "
            "analyst role immediately with no video interview needed. We will email a digital "
            "cheque for 2,400 so you can buy a laptop from our approved vendor and wire back "
            "any remaining balance today."
        ),
        "decision_prompt": "What is the risk in this fake-cheque recruiter scenario?",
        "recommended_action": (
            "Decline the offer and verify directly on Northgate's official careers page. "
            "Never deposit an unsolicited cheque and forward part of the funds elsewhere."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Deposit the cheque and wire the leftover balance once funds appear pending.",
                "feedback": "Pending funds can bounce weeks later, leaving you personally owing the money you wired out.",
            },
            {
                "key": "B", "correct": True,
                "text": "Reject the cheque, ignore the vendor and verify the job on the company's real careers site.",
                "feedback": "Correct. No genuine employer hires without an interview and asks you to wire back cheque funds.",
            },
            {
                "key": "C", "correct": False,
                "text": "Send your bank routing number so they can transfer equipment cash directly.",
                "feedback": "Sharing bank information with an unverified Gmail recruiter exposes you to further fraud.",
            },
        ],
        "indicators": [
            ("Free-mail recruiter address", "A real firm recruits from its corporate domain, not a personal Gmail inbox."),
            ("No interview instant hire", "Skipping normal hiring checks is a classic job-scam lure."),
            ("Cheque overpayment refund", "Asking you to wire back part of a cheque is textbook advance-fee fraud."),
        ],
    },

    # --- QR-code scams / suspicious_link (+2 to reach 5) ---
    {
        "title": "The Cafe Menu Payment Sticker",
        "slug": "the-cafe-menu-payment-sticker",
        "description": "A glossy sticker QR code is pasted over a table payment placard at a busy cafe.",
        "category": "suspicious_link",
        "difficulty": "beginner",
        "fictional_context": "You sit down at Harbor Cafe, a fictional coffee shop that uses table ordering.",
        "message_content": (
            "[QR EXHIBIT · Fictional cafe table sticker]\n"
            "Notice on laminated table card:\n"
            "A slightly misaligned white sticker covers the printed square code.\n"
            "Camera preview URL: https://pay-harborcafe-orders.example.net/checkout?table=12\n"
            "Prompt on page: 'Enter card number and CVV — contactless terminal temporarily offline.'"
        ),
        "decision_prompt": "What is the safest way to pay for your order?",
        "recommended_action": (
            "Do not complete card entry from the sticker. Alert the cafe staff so they can inspect "
            "the table placard and pay at the official counter terminal."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Enter your card details since the page mentions table 12.",
                "feedback": "Attackers physically place stickers over genuine QR codes to send diners to fake card-harvesting pages.",
            },
            {
                "key": "B", "correct": True,
                "text": "Close the preview, inform the staff about the sticker and pay at the counter.",
                "feedback": "Correct. Physical inspection and paying at a known terminal remove the risk of quishing.",
            },
            {
                "key": "C", "correct": False,
                "text": "Switch to a second phone to see if the URL looks cleaner.",
                "feedback": "The destination URL stays identical regardless of which device scans the sticker.",
            },
        ],
        "indicators": [
            ("Physical sticker overlay", "Tampered QR placards are a common real-world quishing attack."),
            ("Unverified payment host", "pay-harborcafe-orders.example.net does not match the cafe's printed menu domain."),
            ("Terminal-offline excuse", "Directing everyone into a raw card-entry form removes normal chip/tap safety."),
        ],
    },
    {
        "title": "The Parking Meter QR Replacement",
        "slug": "the-parking-meter-qr-replacement",
        "description": "A QR decal stuck onto a street parking sign links to an urgent penalty-avoidance page.",
        "category": "suspicious_link",
        "difficulty": "intermediate",
        "fictional_context": "You park in a fictional city centre lot called Cedar Square.",
        "message_content": (
            "[QR EXHIBIT · Fictional street parking decal]\n"
            "Decal stuck on steel post: 'FAST PAY PARKING — Scan to avoid instant £60 ticket.'\n"
            "Camera preview URL: https://city-park-fast.example.org/pay?lot=csq\n"
            "Note: The official council sign two metres away names the ParkGrid mobile app."
        ),
        "decision_prompt": "How should you pay for parking safely?",
        "recommended_action": (
            "Ignore the stuck-on decal and open the official parking app named on the permanent "
            "sign (or pay at the machine directly). Report tampered decals to the lot operator."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Scan the decal quickly so you do not get a £60 fine.",
                "feedback": "Fine threats push rushed card entry on lookalike payment portals.",
            },
            {
                "key": "B", "correct": True,
                "text": "Use the official ParkGrid app named on the permanent sign or the coin/card machine.",
                "feedback": "Correct. Sticking to the official app or physical machine bypasses tampered QR decals completely.",
            },
            {
                "key": "C", "correct": False,
                "text": "Open the preview link on mobile data instead of Wi-Fi.",
                "feedback": "Changing networks does not make a fraudulent destination safe.",
            },
        ],
        "indicators": [
            ("Urgent fine threat", "Instant £60 ticket warnings discourage looking at the permanent council sign."),
            ("Contradicts official app", "The decal routes away from the permanent ParkGrid app signage."),
            ("Third-party domain", "city-park-fast.example.org is an unverified short-lived payment host."),
        ],
    },

    # --- Social media scams (5 brand-new scenarios) ---
    {
        "title": "The Verified-Style Giveaway DM",
        "slug": "the-verified-style-giveaway-dm",
        "description": "A direct message claims you won a flagship laptop giveaway and asks for a shipping fee.",
        "category": "social_media",
        "difficulty": "beginner",
        "fictional_context": "You follow a fictional tech creator called @CircuitBench on a social platform.",
        "message_content": (
            "DM from @CircuitBench_Giveaways01 (created 2 days ago · 48 followers):\n"
            "CONGRATS! You were randomly selected to win a Pro Laptop from our 100K celebration!\n"
            "Claim within 3 hours by paying a refundable 12.99 courier deposit at "
            "hxxps://circuit-claim.example.com and sending us your home address."
        ),
        "decision_prompt": "What gives this giveaway away as a scam?",
        "recommended_action": (
            "Do not pay or share your address. Compare the exact handle against the creator's "
            "real profile, report the impersonation account, and block it."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Pay the 12.99 refundable shipping fee since a laptop is worth far more.",
                "feedback": "Real giveaways never ask winners to pay shipping fees or deposits to unknown links.",
            },
            {
                "key": "B", "correct": True,
                "text": "Check the real account handle, refuse the fee, report the impostor and block it.",
                "feedback": "Correct. New accounts with altered handles and small shipping fees are classic social-media scams.",
            },
            {
                "key": "C", "correct": False,
                "text": "Reply with your address first and ask for tracking before paying.",
                "feedback": "Sharing home address details with a scam account leaks personal information.",
            },
        ],
        "indicators": [
            ("Altered handle & new account", "@CircuitBench_Giveaways01 is 2 days old with 48 followers."),
            ("Advance shipping fee", "Charging a refundable deposit to claim a prize is an advance-fee lure."),
            ("3-hour countdown", "Urgent claim windows stop you checking the real creator's posts."),
        ],
    },
    {
        "title": "The Cloned Colleague Account",
        "slug": "the-cloned-colleague-account",
        "description": "A duplicate profile of a friend messages you asking for an emergency transfer and secrecy.",
        "category": "social_media",
        "difficulty": "beginner",
        "fictional_context": "You already follow your real friend Maya Chen on the same social app.",
        "message_content": (
            "DM from @maya.chen.backup (same profile photo as Maya, 14 mutual followers):\n"
            "Hey, got locked out of my main account! Stuck at the train station and my banking app "
            "is down. Can you send 150 to this wallet link right now? I'll pay you back tonight — "
            "don't message my old phone, I lost it in the cab."
        ),
        "decision_prompt": "What should you do before sending any money?",
        "recommended_action": (
            "Reach the real Maya through a separate trusted channel — a voice call, SMS to her "
            "saved number, or a mutual friend — before transferring anything."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Send the 150 quickly because the profile photo looks identical.",
                "feedback": "Anyone can save a public profile photo and create a backup username in seconds.",
            },
            {
                "key": "B", "correct": True,
                "text": "Verify with the real Maya via her saved phone number or another independent friend.",
                "feedback": "Correct. An out-of-band check catches cloned-account scams immediately.",
            },
            {
                "key": "C", "correct": False,
                "text": "Ask the DM account for a personal trivia question only Maya would know.",
                "feedback": "Scammers frequently pull answers from public posts or simply stall with emotional pressure.",
            },
        ],
        "indicators": [
            ("Backup account pattern", "Claiming to be locked out of a main account explains the duplicate handle."),
            ("Emergency money request", "Stranded travel stories aim to override caution with empathy."),
            ("No-contact excuse", "Saying the old phone is lost blocks verification on a trusted channel."),
        ],
    },
    {
        "title": "The Crypto Mentorship DM",
        "slug": "the-crypto-mentorship-dm",
        "description": "A stranger promotes guaranteed weekly returns inside an invite-only messaging group.",
        "category": "social_media",
        "difficulty": "intermediate",
        "fictional_context": "You commented on a public finance article earlier this week.",
        "message_content": (
            "DM from @ApexSignalMentor:\n"
            "Saw your comment! Our private community uses an institutional trading bot returning "
            "18% GUARANTEED every week with zero drawdown. Only 3 seats left tonight. Deposit "
            "200 into our starter dashboard hxxps://apex-returns.example.net to lock your tier."
        ),
        "decision_prompt": "What is the most reliable signal that this offer is fraudulent?",
        "recommended_action": (
            "Ignore, report and block the sender. Legitimate investments carry risk and never "
            "promise guaranteed high weekly returns via unsolicited social-media DMs."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Deposit 200 to test whether the weekly returns pay out.",
                "feedback": "Fraudulent dashboards often show fake growing balances to lure larger deposits before disappearing.",
            },
            {
                "key": "B", "correct": True,
                "text": "Decline, report the account and never transfer money to guaranteed-return DM schemes.",
                "feedback": "Correct. Guaranteed returns paired with scarcity ('3 seats left') define investment scams.",
            },
            {
                "key": "C", "correct": False,
                "text": "Join the group just to watch screenshots of other members' profits.",
                "feedback": "Private groups are often populated with fake accounts posting fabricated payout screenshots.",
            },
        ],
        "indicators": [
            ("Guaranteed return promise", "18% guaranteed weekly profit with zero risk is financially unrealistic."),
            ("Artificial scarcity", "3 seats left tonight pressures immediate deposits."),
            ("Unsolicited DM funnel", "Pulling strangers from public comments into private dashboards is a common tactic."),
        ],
    },
    {
        "title": "The Blue-Badge Verification Trap",
        "slug": "the-blue-badge-verification-trap",
        "description": "A fake platform support DM threatens to delete your page unless you verify credentials.",
        "category": "social_media",
        "difficulty": "intermediate",
        "fictional_context": "You run a fictional student club account with 3,000 followers.",
        "message_content": (
            "DM from @PlatformSafetyHelpDesk:\n"
            "Final Notice: Multiple copyright complaints were filed against your club account. "
            "Your page will be permanently removed in 6 hours unless you submit an appeal with "
            "your login email, current password and 2FA backup code at: "
            "hxxps://appeal-verify-meta.example.org/form"
        ),
        "decision_prompt": "How do real social platforms notify you about account violations?",
        "recommended_action": (
            "Ignore the DM and check your account status strictly inside the official app's "
            "Settings → Support / Account Status panel. Report the phishing handle."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Fill out the appeal form quickly so the student club keeps its followers.",
                "feedback": "Submitting password and 2FA backup codes hands permanent ownership of the page to attackers.",
            },
            {
                "key": "B", "correct": True,
                "text": "Check Account Status inside the official app settings and report the DM account.",
                "feedback": "Correct. Platforms send policy notices inside official settings panels, never via DM credential forms.",
            },
            {
                "key": "C", "correct": False,
                "text": "Share only your login email and ask them to send evidence of the complaint.",
                "feedback": "Engaging gives attackers confirmation and exposes the account login email.",
            },
        ],
        "indicators": [
            ("Support via DM handle", "Official safety teams do not use ordinary DM accounts to collect appeals."),
            ("Password & 2FA request", "Appeal forms never require passwords or backup recovery codes."),
            ("6-hour deletion threat", "Short removal threats trigger panic over losing community pages."),
        ],
    },
    {
        "title": "The Task-Based Part-Time Job Scam",
        "slug": "the-task-based-part-time-job-scam",
        "description": "A DM recruiter promises daily cash for liking posts, then demands deposit unlocks.",
        "category": "social_media",
        "difficulty": "advanced",
        "fictional_context": "You receive a friendly message offering flexible student income.",
        "message_content": (
            "DM from @GlobalMediaTasks:\n"
            "Earn 70/day liking product videos from your phone! First 3 trial tasks are free and "
            "we send 10 bonus instantly. To unlock high-commission VIP tasks, deposit 150 into the "
            "merchant portal — your commission plus principal unlocks after task 4."
        ),
        "decision_prompt": "Why do task-scam operators sometimes pay a small 10 trial bonus first?",
        "recommended_action": (
            "Stop and disengage immediately. Genuine employers never ask workers to deposit money "
            "to unlock tasks or commissions."
        ),
        "options": [
            {
                "key": "A", "correct": False,
                "text": "Treat the 10 payout as proof it is legitimate and deposit 150 for VIP tasks.",
                "feedback": "Small early payouts are bait designed to build false trust before locking larger deposits.",
            },
            {
                "key": "B", "correct": True,
                "text": "Refuse any deposit-to-earn scheme, block the recruiter and report the account.",
                "feedback": "Correct. Paying to unlock work or commissions is the defining sign of a task scam.",
            },
            {
                "key": "C", "correct": False,
                "text": "Invite friends to split the 150 deposit risk.",
                "feedback": "Splitting a fraudulent deposit simply exposes more people to financial loss.",
            },
        ],
        "indicators": [
            ("Pay-to-work deposit", "Real employers pay you; they never ask you to deposit funds to unlock salary."),
            ("Trust-building tiny payout", "Early small bonuses mask the much larger deposit trap that follows."),
            ("Unrealistic effort-to-pay ratio", "70/day solely for liking videos is a textbook lure."),
        ],
    },
]

ACHIEVEMENTS = [
    {
        "code": "first_defender",
        "title": "First Defender",
        "description": "Complete your first simulation scenario.",
        "category": "milestone",
        "icon_key": "shield",
        "xp_bonus": 50,
    },
    {
        "code": "phishing_hunter",
        "title": "Phishing Hunter",
        "description": "Score correctly on 3 phishing email scenarios.",
        "category": "phishing",
        "icon_key": "mail",
        "xp_bonus": 100,
    },
    {
        "code": "scam_detective",
        "title": "Scam Detective",
        "description": "Complete at least one scenario in 4 different attack categories.",
        "category": "breadth",
        "icon_key": "search",
        "xp_bonus": 120,
    },
    {
        "code": "voice_skeptic",
        "title": "Voice Skeptic",
        "description": "Score correctly on 2 vishing phone-call scenarios.",
        "category": "vishing",
        "icon_key": "phone",
        "xp_bonus": 100,
    },
    {
        "code": "digital_guardian",
        "title": "Digital Guardian",
        "description": "Reach 10 completed scenarios with at least 70% accuracy.",
        "category": "milestone",
        "icon_key": "award",
        "xp_bonus": 200,
    },
    {
        "code": "streak_keeper",
        "title": "Streak Keeper",
        "description": "Maintain a training streak of 3 or more consecutive days.",
        "category": "habit",
        "icon_key": "flame",
        "xp_bonus": 75,
    },
    {
        "code": "deepfake_watcher",
        "title": "Deepfake Watcher",
        "description": "Complete 2 audio investigations inside the Deepfake Awareness Lab.",
        "category": "deepfake",
        "icon_key": "eye",
        "xp_bonus": 100,
    },
    {
        "code": "multilingual_analyst",
        "title": "Multilingual Analyst",
        "description": "Complete Deepfake Awareness Lab audio cases in 2 or more languages.",
        "category": "deepfake",
        "icon_key": "globe",
        "xp_bonus": 150,
    },
    {
        "code": "deepfake_investigator",
        "title": "Deepfake Investigator",
        "description": "Complete all 10 audio cases inside the Deepfake Awareness Lab.",
        "category": "deepfake",
        "icon_key": "shield",
        "xp_bonus": 225,
    },
    {
        "code": "security_master",
        "title": "Security Master",
        "description": "Reach 20 completed scenarios with at least 80% accuracy.",
        "category": "mastery",
        "icon_key": "crown",
        "xp_bonus": 350,
    },
]

def _normalize_indicators(raw: list) -> list[dict]:
    out = []
    for item in raw:
        if isinstance(item, dict):
            out.append(item)
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            out.append({"indicator_text": item[0], "explanation": item[1]})
    return out


def seed_extra_scenarios(db) -> int:
    from app.models import Scenario, ScenarioIndicator, ScenarioOption

    created = 0
    for data in EXTRA_SCENARIOS:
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


def seed_achievements(db) -> int:
    from app.models import Achievement

    created = 0
    for data in ACHIEVEMENTS:
        existing = db.query(Achievement).filter(Achievement.code == data["code"]).first()
        if existing is not None:
            existing.description = data["description"]
            continue
        db.add(Achievement(**data))
        created += 1
    return created


def seed_deepfake_cases(db) -> int:
    from app.deepfake_catalog import ALL_DEEPFAKE_CASES, load_media_manifest
    from app.models import DeepfakeCase

    # Remove legacy video deepfake cases cleanly so the lab stays audio-only.
    db.query(DeepfakeCase).filter(DeepfakeCase.media_type != "voice").delete(synchronize_session=False)

    manifest = load_media_manifest()
    created = 0
    for data in ALL_DEEPFAKE_CASES:
        slug = data["slug"]
        en = data["translations"]["en"]
        media_map = manifest.get("cases", {}).get(slug, {})
        avail_langs = sorted(
            [code for code in data["translations"].keys() if code in media_map]
        )
        if not avail_langs:
            avail_langs = ["en"]

        duration = int(round(max(
            (m.get("duration_seconds", 0) for m in media_map.values()),
            default=0,
        )))

        existing = db.query(DeepfakeCase).filter(DeepfakeCase.slug == slug).first()
        fields = {
            "title": en["title"],
            "media_type": data["media_type"],
            "difficulty": data["difficulty"],
            "description": en["description"],
            "scenario_brief": en["scenario_brief"],
            "media_script": en["spoken_script"],
            "prompt": en["prompt"],
            "recommended_action": en["recommended_action"],
            "indicators_json": json.dumps(_normalize_indicators(en["indicators"]), ensure_ascii=False),
            "options_json": json.dumps(en["options"], ensure_ascii=False),
            "speaker_name": data.get("speaker_name", ""),
            "speaker_role": data.get("speaker_role", ""),
            "organization": data.get("organization", ""),
            "theme_color": data.get("theme_color", "#c6ff00"),
            "is_synthetic": bool(data.get("is_synthetic", True)),
            "correct_trust": data.get("correct_trust", "no"),
            "duration_seconds": duration,
            "available_languages_json": json.dumps(avail_langs),
            "translations_json": json.dumps(data["translations"], ensure_ascii=False),
            "media_manifest_json": json.dumps(media_map, ensure_ascii=False),
        }
        if existing is None:
            db.add(DeepfakeCase(slug=slug, **fields))
            created += 1
        else:
            for k, v in fields.items():
                setattr(existing, k, v)
    return created
