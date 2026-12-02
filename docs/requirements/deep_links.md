## Password Reset Email & Deep-Link Requirements

### Email Delivery

- Use **Resend** for password-reset email delivery.
- Password reset must use an **email link**, not OTP.
- Keep email provider logic behind an email service abstraction.
- Store API keys and email configuration securely using environment variables.
- Email must include DayMark branding, reset link, expiry information, and security notice.
- Support HTML and plain-text email content.

### Token Security

- Generate secure, random reset tokens.
- Store only hashed tokens in the database.
- Tokens must expire after 30 minutes and be single-use.
- Invalidate previous unused reset tokens when generating a new token.
- Never log raw reset tokens or sensitive email/provider data.
- Maintain neutral forgot-password responses to prevent email enumeration.
- Successful password reset must update the password and revoke existing refresh tokens.

### Deep Links

- Support opening reset-password links directly in the Flutter application.
- Handle links when the app is:
  - Already running (warm start).
  - Closed (cold start).
- Extract the token and navigate to the reset-password screen.
- Handle invalid, expired, and already-used tokens safely.
- Preserve the token during navigation and authentication redirects.

### Configuration

- Reset links must be configurable through environment configuration.
- Production links must use HTTPS.
- Domain purchase and production domain configuration are deferred.
- Development link handling must be tested without requiring a purchased domain.

### Testing & Acceptance Criteria

- Verify email delivery and provider failure handling.
- Verify token expiration, single-use, and invalid-token scenarios.
- Verify deep links on Android and iOS.
- Verify cold-start and warm-start navigation.
- Verify password reset and refresh-token revocation.
- Ensure no sensitive tokens appear in logs.

### Scope

- Implement password-reset email delivery and reset-password deep-link handling only.
- Email verification delivery is out of scope for this implementation.
- Avoid unrelated authentication refactoring.
