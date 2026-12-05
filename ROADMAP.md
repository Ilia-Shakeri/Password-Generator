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

The X11 app now hands clipboard ownership to `xclip` when available. Local tests cover the helper call and fallback. The Ubuntu workflow checks the latest copy after the source process exits.
