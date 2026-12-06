=========
Changelog
=========

Version 1.5.0 (fork)
====================

:Date: unreleased

Maintained fork of YoRyan/mailrise, based on upstream ``main`` (60d485e).

- FIX: Start with Apprise 2.x (``AppriseAsset`` no longer accepts ``theme=None``)
- FIX: Read the body of HTML emails with inline images (multipart/related);
  upstream PR #171 by choilund
- FIX: Package the notification icons; they were only included through
  setuptools_scm before
- Add the ``prefer_plain`` option to use the plain text body when an email has
  both a plain text and an HTML body; upstream PR #136 by Matthew Foran,
  defaulting to false here so existing setups keep the HTML body
- Add ``PUID``, ``PGID`` and ``TZ`` Docker build arguments; upstream PR #149 by
  Andreas Brett
- Require Python 3.10+, apprise>=2.0,<3, aiosmtpd>=1.4.6,<2, PyYAML>=6.0.2,<7
- Set the version statically and drop setuptools_scm, setup.py and the
  deprecated universal wheel flag
- Add end-to-end tests for ``json://`` and ``apprise://`` targets
- Note: ``apprise://`` now uses the Apprise API v2 protocol by default; add
  ``?version=1`` for Apprise API servers older than 2.0

Version 1.4.0
=============

:Date: July 21, 2023

- FIX: Make it possible to run Mailrise on Windows
- Upgrade to Apprise v1.4.5
- Add custom routers for programmable notification routing
- Add custom authenticators for programmable authentication

Version 1.3.0
=============

:Date: December 26, 2022

- FIX: Docker image not responding to stop signal
- Upgrade to Apprise v1.2.0
- Upgrade to aiosmtpd v1.4.3, which fixes broken STARTTLS
- Add support for multipart messages produced by Blue Iris
- Add basic authentication
- Add config name wildcarding with fnmatch
- Add more logging messages (-v/-vv) to ease troubleshooting
- Add !env_var directive to read configuration data from environment variables

Version 1.2.1
=============

:Date: February 5, 2022

- Upgrade to Apprise v0.9.7, which, notably, now converts HTML markup to plain text for notifications

Version 1.2.0
=============

:Date: August 28, 2021

- Add the ability to use a full email address as a sender target
- Upgrade to Apprise v0.9.4

Version 1.1.0
=============

:Date: July 16, 2021

- Add customizable template strings for the notification title and body

Version 1.0.1
=============

:Date: June 30, 2021

- FIX: Custom icons not working

Version 1.0.0
=============

:Date: June 30, 2021

- The first public release!
- Based on Apprise v0.9.3