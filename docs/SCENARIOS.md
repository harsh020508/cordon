# Scenario catalogue

`python -m app.export_scenarios` generates this file from `backend/app/seed.py`, `backend/app/seed_extra.py`, and `backend/app/seed_platform.py`.

- 42 reviewed scenarios across 12 categories
- Difficulty split: 17 Easy (`beginner`), 17 Medium (`intermediate`), 8 Hard (`advanced`)

All organizations, people, domains, and transactions are fictional. Domains use `example.com`, `example.net`, and `example.org`. The server keeps the answer key and returns it only after submission.

| Title | Category | Difficulty | Warning signs |
| --- | --- | --- | --- |
| The Payroll Freeze | phishing | beginner | Short deadline, Request for financial details, Do not contact instruction, Unfamiliar sender domain |
| The Shared Invoice | phishing | intermediate | Lookalike domain, Login requested on an external page, Delivery deadline |
| The Executive's Travel Request | phishing | advanced | Authority pressure, Secrecy demand, Unusual payment method, Personal email domain |
| The Parcel Redelivery Fee | phishing | beginner | Small payment demand, Generic greeting, 24-hour deadline |
| The Security Team's Password Reset | phishing | intermediate | Credential and OTP request, Authority pressure, Do not contact instruction, Suspension threat |
| The Missed Delivery Text | smishing | beginner | Shortened link, Short deadline, Threat of return |
| The Bank Fraud Alert Text | smishing | intermediate | Urgency and short deadline, PIN request, Secrecy instruction, Unverified phone number |
| The One-Time Code Job Offer | smishing | advanced | One-time code request, Secrecy instruction, Deadline pressure, Generic opportunity |
| The New Colleague's Helpdesk Chat | impersonation | beginner | Password request, Authority claim, Setup deadline |
| The Vendor's Bank Change | impersonation | intermediate | Payment redirection, Blocked contact, Authority and urgency, Lookalike sender domain |
| The Director's Confidential Transfer | impersonation | advanced | Secrecy demand, No-call instruction, Authority and payment pressure, Unusual channel |
| The QR Code on the Noticeboard | suspicious link | beginner | Unverified QR destination, Deadline and threat, Sensitive details requested |
| The Bonus Portal Link | suspicious link | intermediate | Too-good-to-be-true offer, Shortened link, Financial details requested, Generic greeting and deadline |
| The Document Review Invite | suspicious link | advanced | Lookalike host, Credential request, One-day validity |
| The UPI Refund Reversal | smishing | intermediate | PIN requested to receive money, 15-minute expiry, Lookalike support URL |
| The SIM Deactivation Warning | smishing | advanced | Port-out code request, Banking OTP scare, Blocked official contact |
| The Fake Bank Fraud Desk Call | vishing | beginner | Spoofable caller ID, One-time code request, Keep-on-the-line tactic |
| The Remote Technical Support Call | vishing | beginner | Unsolicited malware scare, Remote-access demand, Secrecy against internal IT |
| The Fake Tax Compliance Call | vishing | intermediate | Arrest threat and 4 PM deadline, Prepaid voucher demand, Refusal to send written notice |
| The IT MFA Fatigue Call | vishing | intermediate | MFA push bombing, Social pretext for approval, Unrequested prompt |
| The Executive Callback Voicemail | vishing | advanced | Unverified backup number, Familiar voice reliance, Bypassed mediation excuse |
| The Fake HR Policy Sign-Off | impersonation | beginner | Impersonated HR domain, Avoid HR ticket line, Benefit loss deadline |
| The Recruiter Equipment Check | impersonation | intermediate | Free-mail recruiter address, No interview instant hire, Cheque overpayment refund |
| The Cafe Menu Payment Sticker | suspicious link | beginner | Physical sticker overlay, Unverified payment host, Terminal-offline excuse |
| The Parking Meter QR Replacement | suspicious link | intermediate | Urgent fine threat, Contradicts official app, Third-party domain |
| The Verified-Style Giveaway DM | social media | beginner | Altered handle & new account, Advance shipping fee, 3-hour countdown |
| The Cloned Colleague Account | social media | beginner | Backup account pattern, Emergency money request, No-contact excuse |
| The Crypto Mentorship DM | social media | intermediate | Guaranteed return promise, Artificial scarcity, Unsolicited DM funnel |
| The Blue-Badge Verification Trap | social media | intermediate | Support via DM handle, Password & 2FA request, 6-hour deletion threat |
| The Task-Based Part-Time Job Scam | social media | advanced | Pay-to-work deposit, Trust-building tiny payout, Unrealistic effort-to-pay ratio |
| The Network Scan Alert | network security | beginner | Many ports contacted quickly, No approved change request, Unknown source host |
| The Brute-Force Login Spike | network security | intermediate | High login attempt volume, Password authentication enabled, Public exposure of management port |
| The Unknown Attachment | malware awareness | beginner | Double extension, High section entropy, Download and injection APIs |
| The Ransomware Note on a Share | malware awareness | advanced | Mass file renaming with extension, Ransom note in the share, Active backup job and connected share |
| The Error Page With a Stack Trace | web security | beginner | Input concatenated into SQL, Database error shown to the user, Search input reflects SQL syntax error |
| The Review That Runs Script | web security | intermediate | Script tag stored and rendered, Cookie readable by JavaScript, External data collection URL |
| The Smart Camera on Guest Wi-Fi | iot security | beginner | Default admin/admin login, Admin page reachable from internet, Old firmware and UPnP enabled |
| The Unencrypted Sensor Feed | iot security | intermediate | Plain HTTP telemetry, No device authentication, Shared network with visitors |
| The Shared Admin Account | identity access | beginner | Shared credentials, Password in a chat, Former member retains access |
| The Orphaned Admin Role | identity access | intermediate | Privileged account with no recent sign-in, Owner has left the organisation, No periodic access review |
| The Reused Team Password | password security | intermediate | Secret committed to source control, Password reuse across services, No multi-factor authentication |
| The Suspicious Password Reset Link | password security | beginner | Reset requested by someone else, Request to forward a link or code, Chat request instead of official support |

## Learning resources

12 guides in `backend/app/seed.py` and `backend/app/seed_platform.py`:

- Social engineering fundamentals (Fundamentals)
- Phishing and smishing (Channels)
- Impersonation and authority pressure (Tactics)
- Urgency, secrecy and emotional manipulation (Tactics)
- Safe URL inspection without opening unknown links (Verification)
- Independent verification (Verification)
- Reporting suspected scams (Response)
- What to do after interacting with a suspicious message (Response)
- Network security fundamentals: flows, scans and brute force (Network security)
- Malware, ransomware and safe handling of suspicious files (Malware awareness)
- Identity, access and least privilege (Identity and access)
- Passwords, recovery and reset safety (Password security)
