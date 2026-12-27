# Security policy

Campus AI V1.5 is a local educational demo. The recommended development servers bind to loopback interfaces. The optional public demo adapter limits chat request size and process-wide chat rate. It is not a hardened production service: authentication, multi-user data isolation, production monitoring and comprehensive abuse protection are outside the project scope.

If you find a vulnerability, use GitHub's private vulnerability reporting feature if it is enabled for this repository. If not, request a private contact channel via GitHub without publishing exploit details, tokens, student data or private logs.

In hosted mode, questions are transmitted to the hosting server for processing. The app does not intentionally persist them on the server, but the hosting provider may process network metadata. Local conversations are kept in browser storage and can be exported; they are not encrypted by this application. Clear history on shared devices. Never enter sensitive student information. The included FAQ answers are fictional.

Dependency versions and audit results change over time. Review installed dependencies with appropriate audit tools before distributing or deploying. The FastAPI interactive Swagger documentation may load third-party assets; the regular frontend is designed for local operation.
