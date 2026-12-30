"""Write architecture/backup-airport-planner.drawio and export every page to site/diagrams.

Run: python architecture/build.py            (add --no-export to write only the draw.io file)
"""
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAWIO = "/Applications/draw.io.app/Contents/MacOS/draw.io"
NAME = "Backup Airport Planner"
INK, BLUE, GRAY, LINE = "#17202b", "#1560b8", "#566272", "#8794a5"
ICON = {"clock": "cloud_scheduler", "job": "cloud_run", "files": "cloud_storage", "table": "bigquery", "registry": "container_registry"}
FILL = {"plain": "#ffffff", "bad": "#fde8e4", "ask": "#fdf0d2", "good": "#e3f4e6", "soft": "#eaf2fd", "gray": "#eef1f5"}


class Page:
    def __init__(self, id, tab, title, note, w, h):
        self.id, self.tab, self.w, self.h, self.cells, self.n = id, tab, w, h, [], 0
        self.text(40, 14, w - 80, 34, f"{NAME}: {title}", 22, INK, True)
        self.text(40, 46, w - 80, 22, note, 13, GRAY)

    def cell(self, value, style, x, y, w, h, id=None):
        self.n += 1
        id = id or f"c{self.n}"
        self.cells.append(f'<mxCell id="{id}" value="{escape(value, quote=True)}" style="{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return id

    def text(self, x, y, w, h, value, size=12, color=INK, bold=False, align="left"):
        self.cell(value, f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=middle;fontFamily=Helvetica;fontSize={size};fontColor={color};fontStyle={int(bold)};", x, y, w, h)

    def zone(self, x, y, w, h, value, color=BLUE):
        self.cell(value, f"rounded=1;arcSize=2;html=1;fillColor=none;strokeColor={color};dashed=1;strokeWidth=1.4;verticalAlign=top;align=left;spacingLeft=10;spacingTop=3;fontSize=13;fontStyle=1;fontFamily=Helvetica;fontColor={color};", x, y, w, h)

    def box(self, id, x, y, value, icon=None, w=164, h=None, fill="plain", dashed=False):
        h = h or (104 if icon else 64)
        self.cell(value, f"rounded=1;arcSize=8;html=1;whiteSpace=wrap;fillColor={FILL[fill]};strokeColor={LINE};strokeWidth=1.2;verticalAlign={'bottom' if icon else 'middle'};spacingBottom={7 if icon else 0};spacingLeft=6;spacingRight=6;fontSize=12;fontFamily=Helvetica;fontColor={INK};dashed={int(dashed)};", x, y, w, h, id)
        if icon:
            self.cell("", f"html=1;fillColor=#4a7fe8;strokeColor=none;shape=mxgraph.gcp2.{ICON[icon]};", x + w / 2 - 19, y + 13, 38, 34)

    def edge(self, a, b, value="", out=None, into=None, dashed=False, points=()):
        side = {"r": (1, .5), "l": (0, .5), "t": (.5, 0), "b": (.5, 1)}
        s = f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeColor={INK};strokeWidth=1.4;endArrow=block;endFill=1;fontSize=12;fontFamily=Helvetica;fontColor={INK};labelBackgroundColor=#ffffff;dashed={int(dashed)};"
        for k, name in ((out, "exit"), (into, "entry")):
            if k:
                px, py = side[k] if isinstance(k, str) else k
                s += f"{name}X={px};{name}Y={py};{name}Dx=0;{name}Dy=0;"
        self.n += 1
        via = '<Array as="points">' + "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in points) + "</Array>" if points else ""
        self.cells.append(f'<mxCell id="e{self.n}" value="{escape(value, quote=True)}" style="{s}" edge="1" parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry">{via}</mxGeometry></mxCell>')

    def arrow(self, x1, y1, x2, y2, value="", dashed=False):
        self.n += 1
        self.cells.append(f'<mxCell id="e{self.n}" value="{escape(value, quote=True)}" style="html=1;strokeColor={INK};strokeWidth=1.4;endArrow=block;endFill=1;fontSize=12;fontFamily=Helvetica;fontColor={INK};labelBackgroundColor=#ffffff;verticalAlign=bottom;dashed={int(dashed)};" edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y1}" as="sourcePoint"/><mxPoint x="{x2}" y="{y2}" as="targetPoint"/></mxGeometry></mxCell>')

    def xml(self):
        return (f'<diagram id="{self.id}" name="{self.tab}"><mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" background="#ffffff"><root>'
                f'<mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(self.cells)}</root></mxGraphModel></diagram>')


def system():
    p = Page("system", "System", "the system on Google Cloud", "Created on 2026-12-30 (UTC) in us-central1 by live/create.sh. The schedules start the two programs, and no program has a public address.", 1500, 860)
    p.zone(40, 84, 1420, 176, "On the developer's computer: from public archives to a tested model", GRAY)
    row = (("files", "<b>Public archives</b><br>2.75 million airport reports, forecasts and guidance"), ("cases", "<b>Cases</b><br>arrival times that need no backup airport by rule"), ("model", "<b>Three methods</b><br>compared on 15 months the model had not seen"), ("backup", "<b>Backup choice</b><br>checked against the weather one hour later"), ("page", "<b>Web page</b><br>replays 30 past days from saved files"))
    for k, (id, text) in enumerate(row):
        p.box(id, 60 + k * 286, 132, text, w=236, h=96, fill="gray" if k == 0 else "soft")
        if k:
            p.edge(row[k - 1][0], id, out="r", into="l")
    p.zone(320, 300, 1140, 520, "Google Cloud, closed to the public")
    p.box("aviation", 40, 380, "<b>Aviation Weather Center</b><br>airport reports and official forecasts", w=210, h=84, fill="gray")
    p.box("lamp", 40, 500, "<b>National Weather Service</b><br>LAMP guidance", w=210, h=84, fill="gray")
    p.box("clock1", 400, 350, "<b>Schedule</b><br>every hour, at minute 50", "clock", w=200)
    p.box("collect", 400, 530, "Job collect: download the newest files", "job", w=200)
    p.box("bucket", 730, 530, "Cloud Storage keeps each file as it was received", "files", w=220)
    p.box("clock2", 1080, 350, "<b>Schedule</b><br>every 3 hours, at minute 1", "clock", w=200)
    p.box("decide", 1080, 530, "Job decide: collect again, then answer", "job", w=200)
    p.box("tables", 1080, 700, "BigQuery keeps answers, outcomes and runs", "table", w=200)
    p.box("registry", 730, 350, "Artifact Registry holds one image for both jobs", "registry", w=220)
    p.box("check", 40, 710, "<b>Comparison</b><br>on the developer's computer", w=210, h=84, fill="good")
    p.edge("aviation", "collect", "", "r", (0, .3), points=[(310, 422), (310, 561)])
    p.edge("lamp", "collect", "", "r", (0, .7), points=[(290, 542), (290, 603)])
    p.edge("clock1", "collect", "start", "b", "t")
    p.edge("clock2", "decide", "start", "b", "t")
    p.edge("collect", "bucket", "raw files", "r", "l")
    p.edge("bucket", "decide", "last 27 hours", "r", "l")
    p.edge("decide", "tables", "save once", "b", "t")
    p.edge("registry", "collect", "image", (.1, 1), (.85, 0), points=[(752, 492), (570, 492)])
    p.edge("registry", "decide", "image", (.9, 1), (.15, 0), points=[(928, 492), (1110, 492)])
    p.edge("tables", "check", "answers and outcomes", "l", "r")
    return p


def decisions():
    p = Page("decisions", "Decisions", "who decides what", "The dispatcher and the captain decide about fuel. The project only shows which flights to look at first.", 1400, 540)
    lanes = (("Python code", 84), ("Tree model", 224), ("Dispatcher and captain", 364))
    for name, y in lanes:
        p.zone(40, y, 1320, 128, name, BLUE if name == "Python code" else GRAY)
    y = [y + 42 for _, y in lanes]
    p.box("a", 60, y[0], "Does the forecast show 2,000 feet and 3 miles for the two hours?", fill="soft", w=230)
    p.box("b", 350, y[0], "Collect the facts known at the decision time", fill="soft", w=200)
    p.box("c", 610, y[1], "Chance of weather below the limit", fill="good", w=210)
    p.box("d", 880, y[0], "Put the flights in order of their chance", fill="soft", w=190)
    p.box("e", 1130, y[0], "Pick the nearest airport with a chance of at most 5%", fill="soft", w=210)
    p.box("f", 60, y[2], "The rule already asks for a backup airport", fill="gray", w=230)
    p.box("g", 1000, y[2], "Decide whether to add the fuel and which backup to name", fill="gray", w=300)
    p.edge("a", "b", "yes", "r", "l")
    p.edge("a", "f", "no", (.85, 1), (.85, 0))
    p.edge("b", "c", "facts", "r", "t")
    p.edge("c", "d", "chance", "r", (.5, 1))
    p.edge("d", "e", out="r", into="l")
    p.edge("e", "g", "suggestion", "b", (.785, 0))
    return p


def sequence():
    p = Page("sequence", "Sequence", "one decision, every three hours", "In the replays on Google Cloud, the program needed at most 12 seconds from its first line to its last save.", 1400, 860)
    names = ["Scheduler", "Job decide", "Weather sources", "Cloud Storage", "BigQuery"]
    X = {n: 140 + k * 280 for k, n in enumerate(names)}
    for n, x in X.items():
        p.box(f"h{x}", x - 85, 86, n, w=170, h=40, fill="soft")
        p.cell("", f"line;direction=south;html=1;strokeColor={LINE};dashed=1;", x - 5, 126, 10, 700)
    J = "Job decide"
    steps = [("Scheduler", J, "1. start, one minute after the hour"), (J, "Weather sources", "2. ask for the newest files"), ("Weather sources", J, "3. reports, forecasts, guidance"), (J, "Cloud Storage", "4. keep them as received"), ("Cloud Storage", J, "5. read the files of the last 27 hours"),
             (None, None, "6. Is the right guidance run there, and a forecast file from the last 65 minutes?"), (None, None, "7. Build the facts, get the chances and put the backup airports in order."),
             (J, "BigQuery", "8. save the answers once"), (J, "BigQuery", "9. save what happened to earlier arrivals"), (J, "BigQuery", "10. save one line about this run")]
    y = 170
    for a, b, text in steps:
        if a:
            p.arrow(X[a], y, X[b], y, text)
        else:
            p.box(f"n{y}", X[J] - 60, y - 24, text, w=580, h=40, fill="ask")
        y += 66
    return p


def states():
    p = Page("states", "States", "what can happen to one arrival time", "An arrival time is one airport at 2, 4, 6 or 8 hours after a decision. An answer never changes after it is saved.", 1400, 500)
    p.box("a", 50, 210, "<b>Decision time</b><br>every 3 hours", w=190, h=72, fill="soft")
    p.box("n", 330, 96, "<b>Left out</b><br>the forecast is below the limit, so the rule already asks for a backup", w=290, h=76, fill="gray")
    p.box("m", 330, 336, "<b>No answer</b><br>a source is missing or damaged, and the reason is saved", w=290, h=76, fill="bad")
    p.box("b", 380, 210, "<b>Answered</b><br>a chance and up to 4 backups", w=240, h=72, fill="ask")
    p.box("c", 730, 210, "<b>Waiting</b><br>until one hour after the arrival time", w=230, h=72, fill="plain")
    p.box("g", 1080, 110, "<b>Good</b><br>every report was at or above the limit", w=260, h=72, fill="good")
    p.box("w", 1080, 210, "<b>Bad</b><br>one or more reports were below the limit", w=260, h=72, fill="bad")
    p.box("u", 1080, 310, "<b>Not known</b><br>there are fewer than two reports", w=260, h=72, fill="gray")
    p.edge("a", "n", "", (.5, 0), "l", points=[(145, 134)])
    p.edge("a", "b", "", "r", "l")
    p.edge("a", "m", "", (.5, 1), "l", points=[(145, 374)])
    p.edge("b", "c", "", "r", "l")
    p.edge("c", "g", "", (1, .2), "l", points=[(1020, 224), (1020, 146)])
    p.edge("c", "w", "", "r", "l")
    p.edge("c", "u", "", (1, .8), "l", points=[(1020, 268), (1020, 346)])
    return p


def data():
    p = Page("data", "Data", "where the data goes", "Raw files and the trained model stay out of the repository. The scripts can make them again.", 1400, 580)
    p.zone(40, 84, 640, 460, "On the computer", GRAY)
    p.zone(710, 84, 310, 460, "In the repository")
    p.zone(1050, 84, 310, 460, "On the web page")
    p.box("raw", 70, 130, "<b>Reports and forecasts</b><br>56 airports, from January 2022", w=220, h=72, fill="gray")
    p.box("lamp", 70, 230, "<b>LAMP guidance</b><br>the run that was ready in time", w=220, h=72, fill="gray")
    p.box("fly", 70, 440, "<b>Flight files</b><br>planned arrivals and diversions", w=220, h=72, fill="gray")
    p.box("cas", 400, 180, "<b>Cases</b><br>2,677,620 arrival times with their facts", w=240, h=72, fill="soft")
    p.box("mod", 400, 310, "<b>Trained methods</b><br>the model and two simpler methods", w=240, h=72, fill="soft")
    p.box("join", 400, 440, "<b>Flights with a chance</b><br>4,720,595 in the test period", w=240, h=72, fill="soft")
    p.box("liv", 750, 180, "<b>Cloud test record</b><br>three replays of one day", w=230, h=72, fill="good")
    p.box("rep", 750, 310, "<b>Results</b><br>source of every number in the README", w=230, h=72, fill="good")
    p.box("res", 1090, 310, "<b>Test results</b><br>by airport and by hours to arrival", w=230, h=72, fill="soft")
    p.box("day", 1090, 440, "<b>30 replay days</b><br>two for each month of the test", w=230, h=72, fill="soft")
    p.edge("raw", "cas", "", "r", (0, .3))
    p.edge("lamp", "cas", "", "r", (0, .75))
    p.edge("cas", "mod", out="b", into="t")
    p.edge("mod", "join", out="b", into="t")
    p.edge("fly", "join", out="r", into="l")
    p.edge("mod", "rep", "test", "r", "l")
    p.edge("mod", "liv", "", (1, .2), "l", points=[(695, 324), (695, 216)])
    p.edge("rep", "res", out="r", into="l")
    p.edge("join", "day", "", "r", "l")
    return p


def failure():
    p = Page("failure", "Failure", "four problems and what happens", "The first three problems were made on purpose in the cloud replays. The fourth was found in a check before the first live start.", 1400, 700)
    rows = [("A decision is started twice", "BigQuery accepts the name of a save only once", "The second start adds no answers", "8 of 8 second starts added nothing, and no answer was repeated"),
            ("The guidance is missing", "The run for this decision time is not in the stored files", "The program gives no answer and saves the reason", "200 arrival times had no answer, and the next decision worked again"),
            ("A forecast file is damaged", "No readable forecast file is from the last 65 minutes", "The program gives no answer and saves the reason", "175 arrival times had no answer, and the next decision worked again"),
            ("The live source writes values in another way", "A comparison with the archive that trained the model", "The reader now writes the values as the archive does", "3,331 of 3,332 reports and all 51 forecasts were equal")]
    for x, t in ((60, "Problem"), (400, "How it is noticed"), (740, "What the code does"), (1080, "Result")):
        p.text(x, 82, 260, 24, t, 14, BLUE, True)
    for k, row in enumerate(rows):
        for j, (t, fill) in enumerate(zip(row, ("bad", "plain", "ask", "good"))):
            p.box(f"r{k}{j}", 60 + j * 340, 116 + k * 142, t, w=260, h=94, fill=fill)
            if j:
                p.edge(f"r{k}{j - 1}", f"r{k}{j}", out="r", into="l")
    return p


def access():
    p = Page("access", "Access", "who can do what", "Taken from live/create.sh.", 1400, 460)
    cols, X, W = ["Who", "Start the jobs", "Read and write the files", "Read and write the tables", "Change the system"], [50, 350, 610, 870, 1130], [290, 250, 250, 250, 210]
    rows = [("The account of the schedules", "yes, only these two", "no", "no", "no"), ("The account of the jobs", "no", "only this bucket", "only this dataset", "no"), ("A visitor without a sign-in", "refused (401)", "refused (401)", "refused (401)", "refused"), ("The project owner", "yes", "yes", "yes", "yes")]
    for x, w, c in zip(X, W, cols):
        p.cell(c, f"html=1;whiteSpace=wrap;fillColor={BLUE};strokeColor=#ffffff;fontColor=#ffffff;fontStyle=1;fontSize=13;fontFamily=Helvetica;", x, 90, w + 10, 44)
    for k, r in enumerate(rows):
        for j, (x, w, t) in enumerate(zip(X, W, r)):
            color = FILL["soft"] if j == 0 else FILL["gray"] if t == "no" else FILL["bad"] if t.startswith("refused") else FILL["good"]
            p.cell(t, f"html=1;whiteSpace=wrap;fillColor={color};strokeColor=#ffffff;fontColor={INK};fontStyle={int(j == 0)};fontSize=13;fontFamily=Helvetica;", x, 134 + k * 64, w + 10, 64)
    p.text(50, 400, 1290, 40, "The three refusals with a number were tried without a sign-in on 2026-12-30 (UTC). The jobs' account may also start BigQuery work in the project, which gives no access to other data.", 13, GRAY)
    return p


def delivery():
    p = Page("delivery", "Delivery", "from idea to a tested system", "Every finished step has a report or a test in the repository. A dashed step was not finished.", 1400, 420)
    steps = [("Plan", "pass rule written before the test", 0), ("Local build", "facts, model, backups, page", 0), ("Test", "15 months, then one closed month", 0), ("Cloud replays", "one past day, three times", 0), ("Three live days", "stopped before the first counted decision", 1), ("Clean up", "every part deleted and checked", 0), ("Publish", "code and story page, after approval", 0)]
    for k, (a, b, later) in enumerate(steps):
        p.box(f"d{k}", 40 + k * 192, 130, f"<b>{a}</b><br>{b}", w=160, h=96, fill="plain" if later else "good", dashed=bool(later))
        if k:
            p.edge(f"d{k - 1}", f"d{k}", out="r", into="l", dashed=bool(later or steps[k - 1][2]))
    p.box("back", 230, 300, "The first model missed the pass rule on the dates kept for choices. It got more facts, and the method it had to beat got the same improvements. The rule did not change.", w=580, h=64, fill="ask")
    p.edge("d1", "back", "tried again before the test", "b", (.141, 0))
    return p


PAGES = [system, decisions, sequence, states, data, failure, access, delivery]


def main():
    pages = [f() for f in PAGES]
    source = ROOT / "architecture/backup-airport-planner.drawio"
    source.write_text(f'<mxfile host="app.diagrams.net" type="device" pages="{len(pages)}">{"".join(p.xml() for p in pages)}</mxfile>\n')
    if "--no-export" in sys.argv:
        return
    from PIL import Image
    out = ROOT / "site/diagrams"
    out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp())
    for k, p in enumerate(pages, 1):
        png = folder / f"{p.id}.png"
        subprocess.run([DRAWIO, "--export", "--format", "png", "--scale", "2", "--border", "20", "--page-index", str(k), "--output", str(png), str(source)], check=True, capture_output=True)
        Image.open(png).convert("RGB").save(out / f"{p.id}.webp", quality=88, method=6)
    shutil.rmtree(folder)


if __name__ == "__main__":
    main()
