import os
SCR = os.path.dirname(os.path.abspath(__file__))
t = open(os.path.join(SCR, "template.html"), encoding="utf-8").read().lstrip("﻿")
css = open(os.path.join(SCR, "dl", "leaflet.css"), encoding="utf-8").read()
data = open(os.path.join(SCR, "work", "payload.json"), encoding="utf-8").read().replace("</", "<\\/")
out = t.replace("__LEAFCSS__", css).replace("__DATA__", data)
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "map.html")
open(p, "w", encoding="utf-8").write(out)
print(p, os.path.getsize(p))
