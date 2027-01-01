"""Defensive educational content for Web Application Security and IoT Security.

This is static, documented teaching material. Cordon does not scan, attack or
inspect any external website, network or device.
"""

from __future__ import annotations

WEB_SECURITY = {
    "domain": "web_security",
    "title": "Web application security",
    "description": "Learn to recognise and prevent the most common web application weaknesses using safe explanations and defensive patterns.",
    "safety_scope": "Educational content only. Cordon does not scan or attack external sites and provides no tool that targets systems without authorisation.",
    "lessons": [
        {
            "slug": "sql-injection",
            "title": "SQL injection",
            "summary": "An attacker inserts database commands through input fields so the application runs them as part of a query.",
            "how_it_works": [
                "The application builds a database query by joining user text directly into SQL commands.",
                "Untrusted input such as a login field or search box changes the meaning of the query.",
                "The query can then return other records, skip a password check, or change data.",
            ],
            "how_to_recognise": [
                "Input that contains quotes, comment markers or SQL keywords changes application behaviour.",
                "Login or search forms return unexpected records or errors mentioning the database.",
                "Code review finds string concatenation or formatting used to build SQL.",
            ],
            "impact": [
                "Exposure of private user records and credentials.",
                "Data loss or tampering through unauthorised writes.",
                "In some setups, full control of the database server.",
            ],
            "prevention": [
                "Use parameterised queries or prepared statements for every query.",
                "Validate input types and lengths on the server, not only in the browser.",
                "Give the application database account only the permissions it needs.",
                "Show generic error messages and log details on the server.",
            ],
            "example": "Unsafe: query = \"SELECT * FROM users WHERE email = '\" + email + \"'\". Safe: use a parameterised statement with email passed as a bound value.",
        },
        {
            "slug": "cross-site-scripting-xss",
            "title": "Cross-site scripting (XSS)",
            "summary": "Untrusted text is shown on a page as executable script, so the attacker's code runs in another user's browser.",
            "how_it_works": [
                "User-supplied content is saved or reflected into a page without output encoding.",
                "The browser treats the injected text as HTML or JavaScript.",
                "The script runs with the trust of the site and can read session data or act as the user.",
            ],
            "how_to_recognise": [
                "Comments, names or profile fields render as markup instead of plain text.",
                "Unescaped input appears in page HTML, attributes or script blocks.",
                "A page shows alert boxes or unexpected redirects after submitting text.",
            ],
            "impact": [
                "Session theft and account takeover.",
                "Actions performed on behalf of the victim.",
                "Defacement or distribution of malicious links.",
            ],
            "prevention": [
                "Encode output for the correct context (HTML, attribute, URL, JavaScript).",
                "Prefer frameworks that escape values by default and avoid raw HTML insertion.",
                "Set a strict Content-Security-Policy that blocks inline scripts.",
                "Mark session cookies HttpOnly so scripts cannot read them.",
            ],
            "example": "Unsafe: element.innerHTML = comment. Safe: element.textContent = comment, or framework text interpolation such as {comment}.",
        },
        {
            "slug": "broken-authentication",
            "title": "Broken authentication",
            "summary": "Weak login, session and password recovery design lets attackers take over accounts without breaking encryption.",
            "how_it_works": [
                "Passwords are weak, reused, stored poorly or can be guessed without rate limits.",
                "Sessions never expire or stay valid after logout or password change.",
                "Password reset flows leak tokens or accept weak identity checks.",
            ],
            "how_to_recognise": [
                "No account lockout or rate limiting on login attempts.",
                "Session identifiers that do not change after sign-in.",
                "Reset links that never expire or reveal whether an email exists.",
            ],
            "impact": [
                "Account takeover and access to private data.",
                "Fraud, impersonation and lateral movement inside a service.",
            ],
            "prevention": [
                "Store passwords with a slow salted hash such as Argon2id or bcrypt.",
                "Enforce rate limits, multi-factor authentication and short-lived sessions.",
                "Revoke sessions on logout and after password changes.",
                "Use single-use, time-limited password reset tokens.",
            ],
            "example": "Cordon stores password hashes with Argon2id, revokes JWT jti values on logout, and expires reset tokens after 30 minutes.",
        },
        {
            "slug": "broken-access-control",
            "title": "Insecure access control",
            "summary": "Users can reach data or actions that belong to another role or another account.",
            "how_it_works": [
                "Authorisation checks happen only in the browser or are missing on some API routes.",
                "Object identifiers are predictable, so changing an ID reads another user's record.",
                "Hidden admin buttons remain callable directly by anyone who sends the request.",
            ],
            "how_to_recognise": [
                "An API returns another user's data when the record ID changes.",
                "A normal user token reaches administrator endpoints.",
                "Frontend hides a button but the backend has no matching check.",
            ],
            "impact": [
                "Disclosure of private learner or customer records.",
                "Unauthorised administrative actions and data changes.",
            ],
            "prevention": [
                "Enforce role and ownership checks on the server for every protected route.",
                "Return 403 or 404 for records the caller does not own.",
                "Test each endpoint with a learner token and a missing token.",
            ],
            "example": "Cordon's FastAPI dependencies reject learner tokens on /api/v1/admin/* with 403 FORBIDDEN.",
        },
        {
            "slug": "security-misconfiguration",
            "title": "Security misconfiguration",
            "summary": "Default settings, debug output or overly open services expose systems without any software bug.",
            "how_it_works": [
                "Default accounts, open cloud storage or verbose stack traces reveal internals.",
                "Unneeded features, ports or HTTP methods stay enabled.",
                "Security headers and CORS rules are missing or set to allow every origin.",
            ],
            "how_to_recognise": [
                "Public error pages show tracebacks or environment values.",
                "Directory listings or default admin pages are reachable.",
                "CORS allows any origin together with credentials.",
            ],
            "impact": [
                "Information leakage that helps further attacks.",
                "Direct access to internal tools or stored files.",
            ],
            "prevention": [
                "Disable debug mode in production and return generic errors.",
                "Keep an explicit allow-list for CORS origins and methods.",
                "Send security headers such as X-Content-Type-Options and Content-Security-Policy.",
                "Keep secrets in environment variables and rotate defaults.",
            ],
            "example": "Cordon sets nosniff, DENY framing, a strict Content-Security-Policy and a fixed FRONTEND_ORIGINS list.",
        },
        {
            "slug": "insecure-file-upload",
            "title": "Insecure file uploads",
            "summary": "Uploaded files are trusted too much, which can lead to script execution, storage abuse or malware distribution.",
            "how_it_works": [
                "The server accepts any file type and stores it under a public web directory.",
                "The original filename is used on disk, allowing path tricks or overwriting.",
                "Uploaded files are executed or rendered in a way that runs code.",
            ],
            "how_to_recognise": [
                "Upload forms accept executables or scripts.",
                "Files are served from the application's own origin without validation.",
                "No size limit or content-type check exists on the server.",
            ],
            "impact": [
                "Remote code execution on the server.",
                "Denial of service through huge files.",
                "Hosting malicious content under a trusted domain.",
            ],
            "prevention": [
                "Allow-list extensions and verify file content, not only the MIME header.",
                "Rename files with generated identifiers and store them outside the web root.",
                "Enforce file-size limits and serve downloads with safe headers.",
                "Parse structured files as data only and never execute uploaded content.",
            ],
            "example": "Cordon stores dataset uploads under generated names, validates them as CSV or JSON text, limits size to 5 MB and never executes them.",
        },
    ],
}

IOT_SECURITY = {
    "domain": "iot_security",
    "title": "IoT security awareness",
    "description": "Understand common weaknesses in connected devices and the practical defences that protect homes, labs and offices.",
    "safety_scope": "Educational and simulated content only. Cordon does not inspect, connect to or scan any real device.",
    "lessons": [
        {
            "slug": "weak-authentication-default-credentials",
            "title": "Weak authentication and default credentials",
            "summary": "Devices shipped with shared default passwords or weak logins are easy targets because owners rarely change them.",
            "how_it_works": [
                "Manufacturers ship devices with predictable default usernames and passwords.",
                "Automated scanners try those defaults on every internet-facing device.",
                "A single compromised camera or router becomes an entry point to the local network.",
            ],
            "how_to_recognise": [
                "Device still accepts admin/admin or a password printed in the manual.",
                "Management page is reachable from the internet.",
                "No option for multi-factor authentication or unique user accounts.",
            ],
            "impact": [
                "Unauthorised access to cameras, sensors or home automation.",
                "Use of hijacked devices in a botnet for DDoS attacks.",
            ],
            "prevention": [
                "Change default credentials before connecting a device.",
                "Put IoT devices on a separate network segment from work laptops.",
                "Disable remote management unless it is needed and secured.",
            ],
            "example": "A fictional smart camera ships with the password \"admin\". An owner changes it to a long unique passphrase and blocks internet access to its admin page.",
        },
        {
            "slug": "insecure-communication",
            "title": "Insecure communication",
            "summary": "Device data travels unencrypted or with weak protocols, so anyone on the network can read or change it.",
            "how_it_works": [
                "Sensors send telemetry over plain HTTP, MQTT or Telnet without encryption.",
                "Traffic crosses shared Wi-Fi or an untrusted network.",
                "An attacker on the same network captures commands or injects false readings.",
            ],
            "how_to_recognise": [
                "Device traffic can be read as plain text in a network capture.",
                "Firmware supports Telnet or unencrypted HTTP for configuration.",
                "Certificates are missing or devices accept any certificate.",
            ],
            "impact": [
                "Leaked camera feeds, health readings or door-lock commands.",
                "False sensor data that triggers unsafe automation.",
            ],
            "prevention": [
                "Prefer TLS and modern versions of MQTT or HTTPS.",
                "Disable Telnet and unencrypted management interfaces.",
                "Use strong Wi-Fi security and isolated VLANs for devices.",
            ],
            "example": "A fictional sensor sends temperature readings over plain HTTP. The team enables TLS and blocks ports 80 and 23 on the device VLAN.",
        },
        {
            "slug": "exposed-services",
            "title": "Exposed services",
            "summary": "IoT devices often open debugging or management ports that should only be reachable locally.",
            "how_it_works": [
                "Firmware exposes SSH, Telnet, web admin or a debug port on all interfaces.",
                "Port forwarding or a misconfigured firewall publishes the device to the internet.",
                "Attackers discover the service and try default credentials or known exploits.",
            ],
            "how_to_recognise": [
                "Device admin page loads from a public IP address.",
                "Router has \"DMZ\" or wide port forwards enabled for devices.",
                "The device answers on several ports that owners never use.",
            ],
            "impact": [
                "Remote compromise of the device.",
                "Access to other systems on the same network.",
                "Privacy loss through exposed cameras or microphones.",
            ],
            "prevention": [
                "Keep device management on the local network only.",
                "Close unused ports and disable UPnP port mapping.",
                "Maintain an inventory of devices and their expected services.",
            ],
            "example": "A fictional smart doorbell opens SSH on the internet. The owner disables the port forward and keeps updates local.",
        },
        {
            "slug": "firmware-security-risks",
            "title": "Firmware security risks",
            "summary": "Outdated, unsigned or unpatched firmware keeps known weaknesses alive in devices that are rarely updated.",
            "how_it_works": [
                "Many devices are never patched after purchase.",
                "Unsigned updates can be replaced with modified firmware.",
                "End-of-support devices stop receiving fixes entirely.",
            ],
            "how_to_recognise": [
                "Firmware version is years behind the vendor's latest release.",
                "Updates download from an unverified source or link.",
                "Device has no automatic security update option.",
            ],
            "impact": [
                "Exploitation of known vulnerabilities.",
                "Persistent backdoors that survive restarts.",
                "Loss of support when the vendor stops updates.",
            ],
            "prevention": [
                "Enable automatic firmware updates where the vendor supports them.",
                "Download updates only from the official vendor site or app.",
                "Replace devices that no longer receive security updates.",
            ],
            "example": "A fictional router has not received a firmware update since 2022. The owner replaces it after checking the vendor's support page.",
        },
        {
            "slug": "device-misconfiguration",
            "title": "Device misconfiguration",
            "summary": "Loose privacy and network settings turn useful devices into easy observation or disruption targets.",
            "how_it_works": [
                "Devices are installed with default privacy settings and broad network access.",
                "UPnP, guest access or cloud sharing enables more reach than needed.",
                "Voice assistants or cameras record more data than the user expects.",
            ],
            "how_to_recognise": [
                "Device settings allow third-party cloud access you did not choose.",
                "Device can reach every computer on the home or office network.",
                "Microphone or camera is active when it should be off.",
            ],
            "impact": [
                "Personal privacy loss inside the home or office.",
                "Lateral movement from an IoT device to work systems.",
            ],
            "prevention": [
                "Review privacy and network settings after installation.",
                "Turn off features you do not use and restrict cloud sharing.",
                "Keep devices on an isolated network and use a firewall rule set.",
            ],
            "example": "A fictional smart speaker is moved to a guest network and its voice history sharing is limited to the owner's account.",
        },
    ],
}

MODULES = {m["domain"]: m for m in (WEB_SECURITY, IOT_SECURITY)}


def list_modules() -> list[dict]:
    return [
        {
            "domain": m["domain"],
            "title": m["title"],
            "description": m["description"],
            "safety_scope": m["safety_scope"],
            "lesson_count": len(m["lessons"]),
        }
        for m in MODULES.values()
    ]


def module_by_domain(domain: str) -> dict | None:
    return MODULES.get(domain)
