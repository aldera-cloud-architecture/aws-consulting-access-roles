# Security Policy

## Reporting a Security Vulnerability

The security of this project and the people who use it is important to Aldera Cloud Architecture Inc. ("Aldera").

If you discover a potential security vulnerability in this repository, its infrastructure templates, scripts, or related documentation, please report it responsibly.

**Please do not disclose suspected security vulnerabilities through public GitHub issues, pull requests, discussions, or other public channels.** Public disclosure before a vulnerability has been assessed and addressed could expose users to unnecessary risk.

### Preferred Reporting Methods

You can report a vulnerability using either of the following methods:

1. **GitHub Private Vulnerability Reporting:** Use the "Report a vulnerability" option in the repository's Security tab. This is the preferred reporting method for vulnerabilities affecting this repository.
2. **Email:** Send a report to [security@aldera.io](mailto:security@aldera.io).

Please include as much of the following information as possible:

- A description of the suspected vulnerability.
- The affected file, component, template, script, or version.
- Steps to reproduce the issue, where applicable.
- The potential security impact.
- Any proof-of-concept material that helps demonstrate the issue.
- Suggested remediation, if you have one.

Please avoid including credentials, private keys, access tokens, personal information, or other sensitive data in your report unless absolutely necessary. If sensitive information is involved, describe the circumstances without reproducing the secret itself.

### Response and Disclosure Expectations

Aldera is an independently operated business, and security reports are reviewed alongside other professional commitments. As a result, responses may not be immediate.

Our intended response targets are:

- **Initial acknowledgment:** Within five business days of receiving a report.
- **Initial assessment:** We will review the report and, where possible, provide an indication of its validity, severity, and potential impact.
- **Further communication:** We will make reasonable efforts to keep the reporter informed as the issue is investigated and addressed.

These are response targets, not guaranteed service levels. More complex issues may require additional investigation, and remediation timelines will depend on the nature and severity of the vulnerability.

If you do not receive an acknowledgment within five business days, you may follow up using the original reporting method.

### Coordinated Disclosure

We ask security researchers to:

- Give Aldera a reasonable opportunity to investigate and address a reported vulnerability before publicly disclosing it.
- Avoid accessing, modifying, or deleting data belonging to others.
- Avoid disrupting services or degrading the availability of systems.
- Avoid testing against infrastructure, accounts, or environments that you do not own or have explicit authorization to assess.
- Avoid actions that could compromise the security or privacy of other users.

Aldera will make reasonable efforts to coordinate disclosure with the reporter once an issue has been understood and, where appropriate, remediated.

We do not require researchers to provide a fixed disclosure embargo, but ask that disclosure timing be discussed in good faith.

### Scope

This policy applies to security vulnerabilities affecting:

- The infrastructure-as-code templates maintained in this repository.
- CloudFormation and Terraform configurations.
- IAM roles, trust policies, and permissions policies.
- Deployment and automation scripts.
- Other security-related code and configuration maintained as part of this project.

This policy does not authorize security testing of Aldera's own infrastructure, client environments, or third-party services. Such testing requires separate, explicit authorization.

### Supported Versions

Security fixes will generally be made available in the latest maintained version of the repository.

Older releases may not receive security updates. Users should review the repository's release history and use the latest applicable version.

### Recognition

Aldera appreciates responsible security research and the time taken to report vulnerabilities privately. Where appropriate, and with the reporter's permission, Aldera may acknowledge their contribution in a security advisory or release announcement.

### No Bug Bounty

Aldera does not currently operate a paid bug bounty program. Reporting a vulnerability does not create an entitlement to financial compensation.

### Contact

For security-related reports and questions:

**Aldera Cloud Architecture Inc.**  
Email: [security@aldera.io](mailto:security@aldera.io)

For non-sensitive questions or general project feedback, please use the repository's public GitHub issue tracker.
