# Security policy

Campus AI V1.5 is a local educational demo. The recommended development servers bind to loopback interfaces. It is not a hardened public service: authentication, multi-user data isolation, deployment security, monitoring and rate limiting are outside this release.

If you find a vulnerability, use GitHub's private vulnerability reporting feature if it is enabled for this repository. If not, request a private contact channel via GitHub without publishing exploit details, tokens, student data or private logs.

Local conversations are kept in browser storage and can be exported; they are not encrypted by this application. Clear history on shared devices. Never enter sensitive student information. The included FAQ answers are fictional.

Dependency versions and audit results change over time. Review installed dependencies with appropriate audit tools before distributing or deploying. The FastAPI interactive Swagger documentation may load third-party assets; the regular frontend is designed for local operation.
