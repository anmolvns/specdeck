# Security Policy

## Supported Versions

SpecDeck is pre-1.0. Security fixes will target the latest released version.

## Reporting a Vulnerability

Please report suspected security issues privately to the project maintainer.
Avoid opening public issues for vulnerabilities until a fix is available.

## Notes for Deployers

- SpecDeck does not implement authentication. Protect the route with your web
  framework or gateway when API documentation should be private.
- Bearer tokens are stored in the browser's `localStorage` for developer
  convenience. Use SpecDeck only in contexts where that tradeoff is acceptable.
- The default template loads Swagger UI, fonts, and icons from public CDNs.
  Vendor or pin those assets yourself if your environment requires fully
  offline or internally hosted documentation.

