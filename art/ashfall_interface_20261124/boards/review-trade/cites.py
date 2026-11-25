"""Print cited source lines so each claim can be checked by eye (review only)."""
S = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/"
cites = [
    ("Scripts/GameSession.cs", [(112, 116), (201, 205), (229, 242), (252, 256), (264, 268), (287, 291), (385, 455), (729, 733), (786, 790), (804, 808)]),
    ("Scripts/CityHud.cs", [(353, 400), (418, 436), (646, 650)]),
    ("Scripts/ItemDetailsView.cs", [(66, 94)]),
    ("Scripts/ConversationCamera.cs", [(80, 86)]),
    ("Scripts/Camera/ConversationCamera.cs", [(80, 86)]),
    ("Scripts/Home/WardHome.cs", [(12, 40)]),
    ("Scripts/NpcAgent.cs", [(66, 77)]),
]
for f, ranges in cites:
    try:
        lines = open(S + f, encoding="utf-8").read().split("\n")
    except OSError as e:
        print("!!", f, e)
        continue
    for a, b in ranges:
        print("=== %s:%d-%d" % (f, a, b))
        for i in range(a, min(b, len(lines)) + 1):
            print("%5d %s" % (i, lines[i - 1][:230]))
