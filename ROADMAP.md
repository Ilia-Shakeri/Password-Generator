# Password Generator upgrade map

Keep the desktop app and its launch filename. Fix one part at a time. Run the checks, update the docs, commit, and push each step in order.

## Baseline review

- [Password Generator.py]: Uses `random` for passwords. Output can be predicted.
- [Password Generator.py]: Selected groups can be left out. Sites can reject the result.
- [Length field]: Blank input raises a Tk error. The button fails without help.
- [Length field]: Typed values bypass the spinbox bounds. The app can make empty passwords or hang on large input.
- [Copy button]: Copies any text in the output field. Errors and typed text can reach the clipboard.
- [Startup]: Requires an undeclared package. A clean Python install cannot open the app.
- [README.md]: Gives the wrong install and launch commands. Setup fails.
- [Tests]: Has no checks. Bugs can ship again.

Python 3.14.5 compiled the original script. Tk 8.6.15 opened a root window on Windows. App launch failed on the missing `pyperclip` import. With that import stubbed, the blank-length crash and error copy were reproduced through the original app methods.

## Steps

| Step | Change | Pass check |
| --- | --- | --- |
| 1 | Review all files and write this map. | Compile the original script and log the startup and input failures. |
| 2 | Move password rules into a small core. Use secure randomness and require all picked groups. | Test all nonempty group sets, length bounds, bad inputs, and a rejected draw. |
| 3 | Fix launch, input, output, and clipboard in the desktop app. Keep the old launch path. | Run on a real Tk window. Test launch, valid and bad inputs, show and hide, copy and copy failure, and keyboard use. |
| 4 | Add repeatable checks and finish the setup and test docs. | Run unit and desktop tests locally. Check the hosted workflow on each configured Python and OS. |
| 5 | Score the result and check the full diff. | List and fix each gap below the target, rerun checks, update docs, commit, and push. Repeat until the score is above 95 or a required check is blocked. |

## Scoring

Score the generator and input rules out of 35, the desktop app and clipboard out of 30, tests and automation out of 25, and setup and docs out of 10. Use the same scale on each pass. Record which checks ran and which still need proof.

Baseline score **30/100 (3/10)**. Generator 8/35, desktop 17/30, tests 0/25, docs 5/10.

## Step checks

1. Original script compiled. Clean launch failed as recorded in the baseline.
2. Five core tests cover all 15 group combinations, range and type checks, missing groups, and rejection of incomplete draws. The original Generate action uses the new core.
3. Desktop checks cover launch, bad lengths, group rules, mask state, keyboard generation, clipboard calls, and error recovery. The app opens on Windows with Python and Tk alone.
4. All four [hosted jobs](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47489969211) passed on Windows and Ubuntu with Python 3.11 and 3.14. The local Windows run passed 16 tests.
5. The local Windows run passed 17 tests and opened and closed the original script from a different working folder. The real clipboard suite runs on the hosted test desktops.

## Review pass

Score before fixes **88/100 (8.8/10)**. Generator 35/35, desktop 24/30, tests 19/25, docs 10/10.

- [Output field]: Copy from hidden output wrote stars. Paste gave junk.
- [Length field]: Out-of-range input could leave focus off the field. Repair took extra steps.
- [Clipboard tests]: Checks used stub calls. Cross-process paste still needed proof.

The hidden output now points to the Copy button. Out-of-range input returns focus to the length field. A separate suite tests real clipboard reads and keeps hidden Copy and Cut from changing the clipboard.

## Final score

**97/100 (9.7/10)**. Generator 35/35, desktop 28/30, tests 24/25, docs 10/10.

All 19 tests passed on each of the four hosted jobs for `bfbf174`. This covers Windows and Ubuntu on Python 3.11 and 3.14, with a second process reading the clipboard. [Hosted run](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47490311871)

The desktop score reflects the X11 clipboard limit after close and the lack of screen-reader checks. The test score reflects use of a virtual display for Linux desktop and clipboard checks. The run covers clipboard reads while the app is open.

## Follow-up steps

1. Keep the X11 copy alive after the app exits. Test the helper and fallback, then have a second process read the last copy after the app exits.
2. Test keyboard navigation and announcements with a screen reader. Record what it reads, where it fails, and how to repeat the check.

The X11 app now hands clipboard ownership to `xclip` when available. Nineteen local tests passed. All four hosted jobs passed for `b3ced1f`. Both Ubuntu jobs ran the X11 test on a fresh Xvfb display. The source process made two copies and exited. A new process read the second copy. [Hosted run](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47491322878)

## Screen reader test

Tested Windows Narrator on Windows 11 build 26200 with Python 3.14.5 and Tk 8.6.15. The app used a fixed test password and stubbed writes to the system clipboard. The hosted suite tested real paste as a separate check.

1. Start Narrator and open the app. Use Narrator key + T to read the title. Narrator spoke the test window title.
2. Tab from the length field to a character group. Use Narrator key + Tab to read focus and Narrator key + Alt + X to open Speech recap. Visual focus moved. Narrator reported a pane. The Windows access tree showed the form as unnamed panes.
3. Submit a bad length, generate with a valid length, and use Copy. The app showed each status. Speech recap omitted the error and both success messages. [Narrator keys](https://support.microsoft.com/en-gb/accessibility/windows/narrator/appendix-b-narrator-keyboard-commands-and-touch-gestures)

- [Form controls]: Narrator misses names, roles, and states. A spoken-use flow fails.
- [Status line]: Narrator misses generate, copy, and length feedback. The user cannot hear the result.

This test covers Narrator with Tk 8.6.15. Tk 9.1 adds screen-reader hooks. That runtime and other screen readers still need a live check. [Tk 9.1 release notes](https://www.tcl-lang.org/software/tcltk/9.1.html)

Follow-up score **96/100 (9.6/10)**. Generator 35/35, desktop 27/30, tests 24/25, docs 10/10. The desktop score reflects the Narrator failure. The Linux test score still reflects use of a virtual display.

## Windows Narrator fix steps

1. Share length parsing, defaults, and group labels between desktop forms. Test the rules and the Tk form.
2. Give Windows a form that exposes field names, roles, and states through Windows UI Automation. Keep the launch filename and test the main flow and the real clipboard.
3. Send status messages through Windows UI Automation. Use Narrator Speech recap to check names, errors, and copy feedback on the running app.

Step 1 moves the shared rules to `password_generator.py`. Core tests check the range, extra spaces, leading zeroes, other numeral forms, and oversized input. All 21 local tests passed.

Step 2 adds a Windows form using Qt Widgets through the `PySide6-Essentials` package. The normal launch script opened and closed it on Windows. Windows UI Automation exposed the two fields, all five checkboxes, and both buttons by name. All 28 local tests passed. The hosted clipboard suite checks paste from this form after the source process exits.

Both Windows jobs passed the form tests and the post-exit clipboard test on Python 3.11 and 3.14. [Shared-rule checks](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47492451774) · [Windows form checks](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47492792842)

Step 3 sends the text of each status to Windows UI Automation. Errors use assertive speech. Success messages use polite speech. Notifications carry short status messages, and the hidden field exposes mask marks. All 29 local tests passed, including an event check for two copies in a row and a failed clipboard write.

## Windows Narrator check

Tested Windows Narrator on Windows 11 build 26200 with Python 3.14.5 and Qt 6.12.1. The app used a fixed test password and stubbed clipboard writes. The hosted Windows tests read real clipboard text from a separate process.

1. Start Narrator and open the Windows form. Use Tab or Alt+P to reach the length field. Speech recap showed **Password length**, the value **20**, and **Lowercase check box checked**.
2. Enter `101` and press Enter. Narrator said **Enter a whole number from 1 to 100**. Enter `20` and press Enter. Narrator said **Password generated**.
3. Use **Copy to Clipboard**. Narrator named the button and said **Password copied**. Move back through the form. Narrator named **Show password** as unchecked and **Generated password** as read-only. It read mask marks for the result. [Narrator keys](https://support.microsoft.com/en-gb/accessibility/windows/narrator/appendix-b-narrator-keyboard-commands-and-touch-gestures)

Final review score **98/100 (9.8/10)**. Generator 35/35, desktop 29/30, tests 24/25, docs 10/10. The live speech check covers Windows Narrator on the stated build. Hosted Linux uses a virtual display.

## Linux Orca fix steps

1. Measure the Tk baseline in an isolated Ubuntu X11 session. Use a known GTK button to check the Orca speech path, then drive the app with keyboard input and a fixed test password.
2. Fix missing labels and spoken status messages through AT-SPI. Keep X11 copy after close and check the Windows form for regressions.
3. Run the full speech check in strict mode and keep it as a hosted regression check.

Step 1 ran Orca 46.1 on Ubuntu 24.04 with Python 3.12.3, Tk 8.6, a private X11 display, and Speech Dispatcher set to silent audio. Orca spoke the GTK control label. It missed all seven app checks for labels, validation, and feedback. The keyboard copy still reached the test clipboard. Run `python3 -B tests/accessibility/orca_smoke.py --baseline` on `7a04eb6` to reproduce that run.

Step 2 runs the Qt form on Linux and Windows. Orca 46.1 with Qt 6.12.1 passed all seven speech checks, including the invalid length and copy message. All nine Qt form tests passed on both systems. Four Linux clipboard tests passed, including paste after the Qt source process exited. Windows kept the same launch command and setup file.

## Linux Orca check

Step 3 adds a strict speech check to the Ubuntu Python 3.14 job. The local Ubuntu 24.04 test used Orca 46.1, Python 3.12.3, Qt 6.12.1, and an isolated X11 display. Orca's own log captured the speech sent to a silent Speech Dispatcher. The test drove the normal launcher with a fixed test password.

All 13 app speech checks passed. Orca spoke the length field, all four character groups and their states, the masked read-only output, the Show password state, and the Generate and Copy buttons. It spoke the invalid length and missing character groups errors, **Password generated**, and **Password copied**. The keyboard paste matched the fixed password. The Linux clipboard suite checked paste from another process after the app exited.

Review score **98/100 (9.8/10)**. Generator 35/35, desktop 29/30, tests 24/25, docs 10/10. That round covered Linux speech on a virtual X11 display.

## Wayland and Windows bundle

1. Check Orca with the native Wayland form and keyboard input, and rerun the X11 speech suite.
2. Build a Windows `.exe` with its runtime files and test a fresh ZIP extract.
3. Publish the tested Windows ZIP and checksum as a release download.

Step 1 ran Orca 46.1 on Ubuntu 24.04, Sway 1.9, and Qt 6.12.1. All 13 speech checks passed for form labels, states, both input errors, and copy feedback. A separate Wayland client read the expected clipboard text while the app was open. XWayland was disabled in Sway. The app had no `DISPLAY` variable. Orca 46 received a separate virtual X display for its legacy modifier setup. All four hosted jobs passed, including both Orca steps. [Hosted run](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47516453175)

Step 2 adds a 4 KB Windows x64 launcher with the official Python 3.14.10 embeddable runtime and Qt 6.12.1. The portable folder includes its Python files, Qt DLLs, and license notes. The ZIP checksum and x64 executable header passed. The app opened in 2.8 seconds from a fresh extract on the Windows 11 test machine with only Windows system folders on `PATH`. It closed cleanly. All nine Qt tests passed with the bundled Python.

Step 3 built and published the v1.0.0 Windows ZIP after all nine bundled Qt tests and the launch check passed. The public ZIP matched its SHA-256 checksum. It opened in 2.3 seconds from a fresh extract on the Windows 11 test machine and closed cleanly. All four jobs on the tagged commit also passed. [Windows release](https://github.com/Ilia-Shakeri/Password-Generator/releases/tag/v1.0.0) · [Release run](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47518617790) · [Test run](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47518617865)

Review score **98/100 (9.8/10)**. Generator 35/35, desktop 29/30, tests 24/25, docs 10/10. The Wayland speech check uses Sway and the Windows x64 launcher is unsigned. The Linux screen-reader runs use virtual displays.

## Windows signing and SmartScreen

1. Fetch and check the current Windows release on a fresh hosted runner.
2. Sign the launcher before it is packed. Require a valid timestamped signature on release copies.
3. Download the signed ZIP in Edge from a fresh Windows 11 guest. Record the download and launch warnings separately.

Step 1 passed the hash, extract, launch, and close checks on Windows 11 and a fresh hosted Windows Server 2025 runner. The public v1.0.0 launcher reported `NotSigned`. The same ZIP was blocked by `-RequireSignature` before launch. [Hosted run](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47519456009)

Step 2 added SHA-256 signing and an RFC 3161 timestamp before packaging. SignTool verified a timestamped Microsoft binary, then signed the staged launcher with a temporary test key. Verification rejected that untrusted certificate and kept the previous ZIP. The test key was removed. The local build and launch check passed, along with all seven core tests and all nine bundled Qt tests. Version tags now build and test the bundle. Public release assets use the signed build and its signature check.

Step 3 needs a publicly trusted publisher signing key and a fresh Windows 11 browser and desktop test. The current public release is v1.0.0 and unsigned. The signed SmartScreen check waits for a signer. [SmartScreen rules](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)

The public download check also runs on a fresh hosted Windows 11 Arm machine, where Windows runs the x64 launcher under emulation. The first guest run opened and closed the app. A locked Qt DLL blocked test cleanup. The cleanup now retries brief file locks. The local test passed with two simulated locks. The hosted jobs use a scripted download and launch. The SmartScreen check uses Edge and File Explorer. [First guest run](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47519938171)

The rerun passed on Windows Server 2025 x64, build 26100.33828, and Windows 11 Enterprise Arm, build 26200.9974. Both guests verified the public ZIP checksum and opened and closed the launcher from a fresh extract. Both reported `NotSigned`. The full test matrix passed on the same commit. [Download checks](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47520216402) · [Test run](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47520216094)

Code and build review **98/100 (9.8/10)**. The public signing and first-launch checks are still open.

## Free Windows signing setup

1. Check the free program terms and put the app name and version in the launcher.
2. Build the signing input on a GitHub-hosted Windows runner and check the signer setup.
3. Sign after the provider accepts the project. Test the signed public ZIP on clean Windows 11 with Edge and SmartScreen.

Step 1 found SignPath Foundation's free program for released open-source apps. This repo is public, uses MIT, and has a v1.0.0 Windows ZIP. The foundation checks project reputation and approves access. The owner must complete account setup. SignPath requires multi-factor login for project members and manual approval for each signing request. [Apply](https://signpath.org/apply) · [Program terms](https://signpath.org/terms) · [Account terms](https://signpath.io/terms-of-service)

The versioned local launcher reported product name `Password Generator`, product version `1.0.1.0`, and file version `1.0.1.0`. The ZIP hash, extract, launch, and close test passed. Four invalid version forms were rejected. The published v1.0.0 ZIP is still unsigned.

Step 2 prepares a hosted build that uploads the launcher as the sole signing input. The SignPath config checks its name and version. A manual run on a release tag can request signing after the owner's account and policy are ready. Before upload, the signed bundle must pass the hash, embedded signature, timestamp, version, and launch checks. The local pack check rejected an unsigned launcher, the version check rejected a mismatch, and all 7 core and 9 bundled Qt tests passed. Local checks also blocked signing from a branch or without provider settings. The first hosted candidate run was queued when this result was recorded. [Hosted candidate](https://github.com/Ilia-Shakeri/Password-Generator/actions/runs/47521620917) · [SignPath runner guide](https://docs.signpath.io/trusted-build-systems/github)

For the application, use this public MIT repo and the v1.0.0 Windows release. The project is an offline password generator. The signing scope is the x64 `Password Generator.exe` launcher. Python and Qt remain upstream builds. The provider needs to approve the project before the signed download and SmartScreen test can run. [Repository](https://github.com/Ilia-Shakeri/Password-Generator) · [Existing release](https://github.com/Ilia-Shakeri/Password-Generator/releases/tag/v1.0.0)

Code and build review **98/100 (9.8/10)**. The public signature and clean Windows SmartScreen check are still open.
