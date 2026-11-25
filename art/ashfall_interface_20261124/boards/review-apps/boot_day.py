"""Copy the apps boot board into review-apps with the 13:00 day frame behind it (contrast check only)."""
import pathlib
src = pathlib.Path("/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps/html/boot-2-complete.html")
out = pathlib.Path(__file__).with_name("boot-2-day.html")
t = src.read_text()
t = t.replace("../apps.css", "../apps/apps.css").replace("../boards.js", "../apps/boards.js")
t = t.replace("../assets/frame-boot-1700.png", "../apps/assets/frame-day-1300.png")
out.write_text(t)
print(out)
