# Lotro Bot v4

This project automates farming, cooking and crop processing in The Lord of the Rings Online.

This Windows project uses Python 3.11 and its standard library. No pip installation or administrator access is needed. Start in the project directory. Logs go to logs/ under the working directory.

## Window safety

After starting a task, focus LOTRO within five seconds. Keep the game visible and stationary. Hold F12 to stop. A detected focus change ends the session. The bot never switches apps or takes focus back. It checks the window title and executable name at startup and monitors the original window, thread, process ID and bounds. These checks do not authenticate the game binary.

Input uses targeted Windows messages only. LOTRO may ignore them, particularly keyboard shortcuts. Logs describe attempted actions, not confirmed results. There is no desktop-wide fallback. The bot cannot tell which in-game button is at a coordinate. Screen layout and scaling matter.

## Checks

- Run python -S -m unittest discover -v for simulated safety tests without a game client.
- Run python -S main.py --test for a read-only check of the configured rectangle corners. Focus LOTRO during the countdown. This check sends no clicks or keys.

LOTRO Code of Conduct rule 18 prohibits unauthorized bots. Account suspension or termination is possible.
https://help.standingstonegames.com/hc/en-us/articles/4836378846355-LOTRO-Code-of-Conduct
